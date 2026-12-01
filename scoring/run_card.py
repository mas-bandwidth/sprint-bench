#!/usr/bin/env python3
"""Run one sprint-bench card end to end on a local machine.

  ./run.sh cards/<language>/<feature>.md <solution-dir>
  ./run.sh <language>/<feature> <solution-dir>

It exports the card's pinned BASE commit of mas-bandwidth/schema, overlays
the solution directory on it, runs the card's DONE-WHEN gate, then scores
the result against the slot's full case ledger with scoring/score.py. The
last line of output is a JSON result object. Exit status 0 means the gate
passed and the referee is green.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_URL = "https://github.com/mas-bandwidth/schema.git"


def parse_card(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing front matter")
    front, body = text[4:].split("\n---\n", 1)
    meta = {}
    for line in front.splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            meta[k.strip()] = v.strip()
    base = re.search(r"^BASE: ([0-9a-f]{40})$", body, re.M)
    done = re.search(r"^DONE-WHEN: (.+)$", body, re.M)
    if not base or not done:
        raise ValueError(f"{path}: body lacks BASE or DONE-WHEN")
    meta["base_sha"] = base.group(1)
    meta["done_when"] = done.group(1)
    return meta


def schema_export(base_sha: str, lang: str, dest: Path) -> None:
    """Export the card's pinned schema commit, fetched by its sprint-cards tag.

    The schema repository carries one tag per card language,
    sprint-cards/<language>, at the pinned BASE commit. Fetch just that
    tag (never the whole history), verify the fetched commit is the pin,
    and export it. The exported tree is cached per (language, pin).
    """
    cache = Path(os.environ.get("SPRINT_BENCH_CACHE") or os.environ.get("SPRINT_CARDS_CACHE") or Path.home() / ".cache" / "sprint-bench")
    cached = cache / "exports" / f"{lang}-{base_sha}"
    if cached.is_dir():
        shutil.copytree(cached, dest)
        return
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as td:
        repo = Path(td) / "repo"
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", SCHEMA_URL], check=True)
        tag = f"sprint-cards/{lang}"
        got = subprocess.run(["git", "-C", str(repo), "fetch", "--quiet", "--depth", "1", "origin", "tag", tag],
                             capture_output=True)
        if got.returncode != 0:
            subprocess.run(["git", "-C", str(repo), "fetch", "--quiet", "--depth", "1", "origin", base_sha],
                           check=True)
        fetched = subprocess.run(["git", "-C", str(repo), "rev-parse", "FETCH_HEAD"],
                                 capture_output=True, text=True, check=True).stdout.strip()
        if fetched != base_sha:
            raise ValueError(f"{tag} resolves to {fetched}, not the card's pin {base_sha}")
        archive = subprocess.run(["git", "-C", str(repo), "archive", "FETCH_HEAD"],
                                 capture_output=True, check=True)
        staging = Path(td) / "tree"
        staging.mkdir()
        subprocess.run(["tar", "-x", "-C", str(staging)], input=archive.stdout, check=True)
        cached.parent.mkdir(parents=True, exist_ok=True)
        # Concurrent first runs race here: publish by atomic rename and
        # tolerate the loser finding the winner's export already in place.
        try:
            os.rename(staging, cached)
        except OSError:
            if not cached.is_dir():
                raise
    shutil.copytree(cached, dest)


def overlay(solution: Path, candidate: Path) -> None:
    for src in solution.rglob("*"):
        if ".git" in src.parts:
            continue
        rel = src.relative_to(solution)
        dst = candidate / rel
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


def toolchain_env() -> dict:
    """Discover the card toolchains on PATH, under the names briefs use.

    Card DONE-WHEN lines name tools by environment variable ($JAVA_HOME,
    $JUNIT_CONSOLE, $GODOT, $GOOSE, $GOOSE_STDLIB, $LOBSTER — the only
    change from the proven bodies). Set each from PATH when the caller
    has not already set it.
    """
    env = dict(os.environ)
    javac = shutil.which("javac")
    if javac and "JAVA_HOME" not in env:
        env["JAVA_HOME"] = str(Path(javac).resolve().parent.parent)
    if "JUNIT_CONSOLE" not in env:
        for cand in [Path("/usr/share/java/junit-platform-console-standalone.jar"),
                     Path.home() / ".local/share/junit/junit-platform-console-standalone.jar"]:
            if cand.is_file():
                env["JUNIT_CONSOLE"] = str(cand)
                break
    godot = shutil.which("godot") or shutil.which("Godot")
    if godot and "GODOT" not in env:
        env["GODOT"] = godot
    goose = shutil.which("goose")
    if goose:
        if "GOOSE" not in env:
            env["GOOSE"] = goose
        if "GOOSE_STDLIB" not in env:
            env["GOOSE_STDLIB"] = str(Path(goose).resolve().parent / "stdlib")
    lobster = shutil.which("lobster")
    if lobster and "LOBSTER" not in env:
        env["LOBSTER"] = lobster
    return env


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--diagnose"]
    diagnose = len(args) != len(sys.argv[1:])
    if len(args) != 2:
        print("usage: run.sh [--diagnose] <card> <solution-dir>", file=sys.stderr)
        return 2
    card_arg, solution_arg = args[0], Path(args[1]).resolve()
    card_path = Path(card_arg)
    if not card_path.is_file():
        card_path = ROOT / "cards" / (card_arg if card_arg.endswith(".md") else card_arg + ".md")
    if not card_path.is_file() or not solution_arg.is_dir():
        print(f"card {card_path} or solution {solution_arg} not found", file=sys.stderr)
        return 2
    meta = parse_card(card_path)
    lang, slot = meta["language"], meta["slot"]

    with tempfile.TemporaryDirectory(prefix="sprint-bench-run-") as td:
        candidate = Path(td) / "candidate"
        schema_export(meta["base_sha"], lang, candidate)
        overlay(solution_arg, candidate)

        gate = subprocess.run(["/bin/sh", "-c", meta["done_when"]], cwd=candidate,
                              env=toolchain_env(), capture_output=True, text=True, timeout=900)
        sys.stdout.write(gate.stdout[-4000:])
        sys.stderr.write(gate.stderr[-4000:])

        score_argv = [sys.executable, str(ROOT / "scoring" / "score.py")]
        if diagnose:
            score_argv.append("--diagnose")
        score_argv += [lang, slot, str(candidate)]
        score = subprocess.run(score_argv, env=toolchain_env(),
                               capture_output=True, text=True, timeout=1800)
        sys.stdout.write(score.stdout)
        sys.stderr.write(score.stderr)
        referee = "green" if "REFEREE_VERDICT=green" in score.stdout else (
            "unsupported" if score.returncode == 2 else "red")
        ledger = ROOT / "scoring" / "cases" / (slot + ".jsonl")
        cases = sum(1 for line in ledger.read_text().splitlines() if line.strip()) if ledger.is_file() else 0
        result = {
            "card": f"{lang}/{card_path.stem}",
            "slot": slot,
            "base": meta["base_sha"],
            "gate_exit": gate.returncode,
            "referee": referee,
            "cases": cases,
            "verdict": "pass" if gate.returncode == 0 and referee == "green" else "fail",
        }
        print(json.dumps(result))
        return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
