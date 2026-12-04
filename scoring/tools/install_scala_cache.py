#!/usr/bin/env python3
"""Install the pinned offline Scala cache on one host. Idempotent; made to be one step of a fleet play.

  install_scala_cache.py --lock scala-coursier.lock --dest /opt/nova/sdk/coursier-schema [--check-scala]

It needs only python3 and this file plus the lock (scoring/toolchains/scala-coursier.lock):
copy both to the host and run it as the user that owns the destination's parent.

What it does, in order:
1. If DEST already holds every locked file with its SHA-256, it changes nothing.
2. Otherwise it builds a complete copy beside DEST: files already present and correct are
   reused, the rest are fetched from Maven Central by the lock's exact paths, and every file is
   checked against its SHA-256. A file that does not match stops the run with DEST untouched.
3. It swaps the verified copy into place (one rename; the previous DEST is kept beside it until
   the swap is done, then removed) and makes it read-only.
4. It verifies DEST again, every file by SHA-256.
5. With --check-scala it runs one real offline Scala check against DEST, the way a scala card's
   gate does: scala-cli test, Scala 3.10.1, MUnit 1.2.1, COURSIER_MODE=offline, a fresh home.
   This needs scala-cli and a JDK 21 on PATH (or JAVA_HOME).

The cache layout is coursier's own: DEST/https/repo1.maven.org/maven2/<path>. Point both walls
at the same directory: the solver's and the scorer's COURSIER_CACHE, read-only.

The last line of output is `changed=true` or `changed=false`. Exit 0: DEST is complete and
verified (and the Scala check passed, if asked). Exit 1: it is not; the reason is printed.

As a play step:

  - name: pinned offline Scala cache
    ansible.builtin.command:
      argv: [python3, "{{ stage }}/install_scala_cache.py", --lock, "{{ stage }}/scala-coursier.lock",
             --dest, /opt/nova/sdk/coursier-schema, --check-scala]
    register: scala_cache
    changed_when: "'changed=true' in scala_cache.stdout"
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

MAVEN = "https://repo1.maven.org/maven2/"
SUITE = """package sprint
class SlotSuite extends munit.FunSuite:
  test("the pinned toolchain compiles and runs a test offline") {
    assertEquals(List(1, 2, 3).map(_ * 2).sum, 12)
  }
"""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_lock(path: Path) -> list[tuple[str, str]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            digest, rel = line.split(None, 1)
            if len(digest) != 64 or rel.startswith(("/", "..")) or "/../" in rel:
                raise SystemExit(f"bad lock line: {line}")
            rows.append((digest, rel))
    if not rows:
        raise SystemExit("the lock is empty")
    return rows


def place(dest: Path, rel: str) -> Path:
    return dest / "https" / "repo1.maven.org" / "maven2" / rel


def problem(dest: Path, lock) -> str:
    for digest, rel in lock:
        path = place(dest, rel)
        if not path.is_file():
            return f"{rel} is missing"
        if sha256(path) != digest:
            return f"{rel} does not match its pinned SHA-256"
    return ""


def writable(tree: Path, on: bool) -> None:
    for root, dirs, files in os.walk(tree):
        for name in dirs + files:
            p = Path(root) / name
            mode = p.stat().st_mode
            p.chmod(mode | stat.S_IWUSR if on else mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    mode = tree.stat().st_mode
    tree.chmod(mode | stat.S_IWUSR if on else mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def build(dest: Path, staging: Path, lock) -> None:
    for digest, rel in lock:
        target = place(staging, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        have = place(dest, rel)
        if have.is_file() and sha256(have) == digest:
            shutil.copyfile(have, target)
        else:
            request = urllib.request.Request(MAVEN + rel, headers={"User-Agent": "sprint-bench"})
            with urllib.request.urlopen(request, timeout=120) as resp, target.open("wb") as out:
                shutil.copyfileobj(resp, out)
            print("fetched", rel)
        if sha256(target) != digest:
            raise SystemExit(f"{rel}: does not match its pinned SHA-256; {dest} left as it was")


def check_scala(dest: Path) -> str:
    java_home = os.environ.get("JAVA_HOME")
    if not java_home:
        javac = shutil.which("javac")
        java_home = str(Path(javac).resolve().parent.parent) if javac else ""
    if not shutil.which("scala-cli") or not java_home:
        return "scala-cli or a JDK is not on PATH"
    with tempfile.TemporaryDirectory(prefix="scala-check-") as td:
        work = Path(td)
        (work / "SlotSuite.scala").write_text(SUITE, encoding="utf-8")
        for sub in ("home", "tmp"):
            (work / sub).mkdir()
        argv = ["scala-cli", f"-Duser.home={work / 'home'}", f"-Djava.io.tmpdir={work / 'tmp'}",
                "test", "--server=false", "--scala", "3.10.1", "--dependency", "org.scalameta::munit:1.2.1",
                "--java-opt", f"-Duser.home={work / 'home'}", "--java-opt", f"-Djava.io.tmpdir={work / 'tmp'}",
                "--require-tests", "--test-only", "sprint.SlotSuite", "--workspace", str(work / "build"),
                "--java-home", java_home, str(work / "SlotSuite.scala")]
        env = {**os.environ, "COURSIER_CACHE": str(dest), "COURSIER_MODE": "offline"}
        try:
            ran = subprocess.run(argv, env=env, capture_output=True, text=True, errors="replace", timeout=600)
        except subprocess.TimeoutExpired:
            return "the offline Scala check did not finish in 600 s"
        if ran.returncode != 0:
            return "the offline Scala check failed:\n" + (ran.stdout + ran.stderr)[-1500:]
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description="Install the pinned offline Scala cache (idempotent).")
    ap.add_argument("--lock", required=True, type=Path)
    ap.add_argument("--dest", required=True, type=Path)
    ap.add_argument("--check-scala", action="store_true")
    ap.add_argument("--verify-only", action="store_true", help="change nothing; only verify DEST")
    args = ap.parse_args()
    lock = read_lock(args.lock)
    dest = args.dest.resolve()
    changed = False
    found = problem(dest, lock)
    if found and args.verify_only:
        print(f"{dest}: {found}")
        print("changed=false")
        return 1
    if found:
        print(f"{dest}: {found}; installing")
        staging = dest.with_name(dest.name + f".staging.{os.getpid()}")
        old = dest.with_name(dest.name + f".old.{os.getpid()}")
        shutil.rmtree(staging, ignore_errors=True)
        try:
            build(dest, staging, lock)
            left = problem(staging, lock)
            if left:
                raise SystemExit(f"staging copy incomplete: {left}; {dest} left as it was")
            if dest.exists():
                os.rename(dest, old)
            os.rename(staging, dest)
            if old.exists():
                writable(old, True)
                shutil.rmtree(old)
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
        writable(dest, False)
        changed = True
    left = problem(dest, lock)
    if left:
        print(f"{dest}: {left}")
        print(f"changed={'true' if changed else 'false'}")
        return 1
    print(f"{dest}: {len(lock)} pinned files present, each verified by SHA-256")
    if args.check_scala:
        failed = check_scala(dest)
        if failed:
            print(failed)
            print(f"changed={'true' if changed else 'false'}")
            return 1
        print("offline Scala check: scala-cli test, Scala 3.10.1, MUnit 1.2.1: passed")
    print(f"changed={'true' if changed else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
