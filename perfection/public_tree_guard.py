#!/usr/bin/env python3
"""Refuse a sprint-bench tree that carries private scoring material.

  python3 perfection/public_tree_guard.py [ROOT]      exit 0 when clean, 1 with one line per problem

sprint-bench is public. It must never hold:
  - a scored case ledger: any file with a row that carries an expected reply (a JSON object with
    "expected" beside "request", "case" or "input"), except the declared public ledgers listed by
    path and SHA-256 in perfection/public-ledgers.sha256;
  - an archive (gzip, zip, xz, bzip2, 7z, tar), which could hide either of the above;
  - a proof receipt under perfection/receipts/ that holds raw grader output, expected values or a
    host other than a neutral platform label (receipt_io.check_public);
  - a machine's name or a user's home directory in any text file. Always refused: names under .local
    or .ts.net, tailnet names (tail<hex>), and /home/<user>/ or /Users/<user>/ paths. When a private
    host list is present, each name on it is refused too, as a whole word (hyphens and underscores delimit) in any case, with or without
    its hyphens. The list is never in this repository (that would publish it): it is read from the file
    $SPRINT_BENCH_PRIVATE_HOSTS names, else ~/.config/sprint-bench/private-hosts; one name per line,
    # comments allowed. Public CI has no list and runs the generic checks alone. Name dictionary-word
    hosts in a host-like form (e.g. its .lan or user@ spelling) so prose does not trip the check.
The files checked are the ones Git tracks (all regular files when ROOT is not a Git checkout).
"""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import receipt_io  # noqa: E402

ALLOWLIST = "perfection/public-ledgers.sha256"
ROW_KEYS = ("request", "case", "input")
ARCHIVE_SUFFIXES = (".tgz", ".tar", ".gz", ".zip", ".xz", ".bz2", ".7z", ".zst")
ARCHIVE_MAGIC = (b"\x1f\x8b", b"PK\x03\x04", b"\xfd7zXZ\x00", b"BZh", b"7z\xbc\xaf\x27\x1c", b"\x28\xb5\x2f\xfd")


# Generic host and home-path shapes: no fleet names are needed to recognise these.
GENERIC_HOSTS = re.compile(
    r"(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:local|ts\.net)(?![\w-])"
    r"|(?<![\w-])tail[0-9a-f]{4,}(?![\w-])"
    r"|(?<![\w$}.~])/(?:home|Users)/[a-z_][a-z0-9_.-]*/", re.I)


def private_hosts(environ=None) -> list[str]:
    """The private host list, when one is present on this machine ([] otherwise)."""
    environ = os.environ if environ is None else environ
    named = environ.get("SPRINT_BENCH_PRIVATE_HOSTS", "")
    path = Path(named) if named else Path(environ.get("HOME", "/nonexistent")) / ".config/sprint-bench/private-hosts"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        if named:  # named and unreadable: fail closed rather than silently check less
            raise SystemExit(f"public tree guard: SPRINT_BENCH_PRIVATE_HOSTS names {named}, which cannot be read")
        return []
    return [line.split("#", 1)[0].strip() for line in text.splitlines() if line.split("#", 1)[0].strip()]


def host_pattern(hosts: list[str]):
    """One regex for the generic shapes and every listed name (whole word, any case, hyphens optional)."""
    names = sorted({h.lower() for h in hosts if h}, key=len, reverse=True)
    if not names:
        return GENERIC_HOSTS
    listed = "|".join("-?".join(re.escape(part) for part in name.split("-")) for name in names)
    return re.compile(GENERIC_HOSTS.pattern + r"|(?<![A-Za-z0-9])(?:" + listed + r")(?![A-Za-z0-9])", re.I)


def tracked(root: Path) -> list[str]:
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True).stdout
        if out:
            return sorted(p for p in out.decode("utf-8", "surrogateescape").split("\0") if p)
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted(str(p.relative_to(root)) for p in root.rglob("*")
                  if p.is_file() and not p.is_symlink() and ".git" not in p.relative_to(root).parts)


def allowlist(root: Path) -> dict[str, str]:
    allowed = {}
    path = root / ALLOWLIST
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                digest, name = line.split("  ", 1)
                allowed[name] = digest
    return allowed


def is_ledger_row(value) -> bool:
    return isinstance(value, dict) and "expected" in value and any(k in value for k in ROW_KEYS)


def carries_ledger_rows(data: bytes) -> bool:
    if b'"expected"' not in data:
        return False
    text = data.decode("utf-8", "replace")
    try:
        whole = json.loads(text)
    except ValueError:
        whole = None
    stack = [whole]
    while stack:  # a JSON document holding rows anywhere inside it
        item = stack.pop()
        if is_ledger_row(item):
            return True
        if isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    for line in text.splitlines():  # JSON Lines, or rows pasted into any text file
        line = line.strip().rstrip(",")
        if line.startswith("{") and '"expected"' in line:
            try:
                if is_ledger_row(json.loads(line)):
                    return True
            except ValueError:
                continue
    return False


def problems(root: Path, hosts: list[str] | None = None) -> list[str]:
    """Every problem in the tree; hosts is the private host list (read from this machine when None)."""
    root = Path(root)
    allowed = allowlist(root)
    pattern = host_pattern(private_hosts() if hosts is None else hosts)
    found = []
    for name in tracked(root):
        path = root / name
        if not path.is_file() or path.is_symlink():
            continue
        data = path.read_bytes()
        if name.lower().endswith(ARCHIVE_SUFFIXES) or data.startswith(ARCHIVE_MAGIC) or data[257:262] == b"ustar":
            found.append(f"{name}: an archive; sprint-bench holds no archives")
            continue
        if b"\0" not in data[:8192]:  # text: no machine names or home directories
            hit = pattern.search(data.decode("utf-8", "replace"))
            if hit:
                line = data[:hit.start()].count(b"\n") + 1
                found.append(f"{name}:{line}: a machine name or home directory ({len(hit.group(0))} characters); "
                             "use a neutral label such as linux-x86_64 or bench-a")
        if name.startswith("perfection/receipts/") and name.endswith(".json"):
            try:
                receipt_io.check_public(json.loads(data))
            except ValueError:
                found.append(f"{name}: a receipt with a field or value outside the public allowlist "
                              "(raw output, expected values or a host name)")
            continue
        if carries_ledger_rows(data):
            digest = hashlib.sha256(data).hexdigest()
            if name not in allowed:
                found.append(f"{name}: rows with expected replies (a case ledger) outside {ALLOWLIST}")
            elif allowed[name] != digest:
                found.append(f"{name}: a declared public ledger whose SHA-256 {digest} is not the one in {ALLOWLIST}")
    return found


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else HERE.parent
    found = problems(root)
    print("\n".join(found) if found else "public tree guard: clean")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
