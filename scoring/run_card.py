#!/usr/bin/env python3
"""Run one sprint-card end to end on a local machine.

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


def schema_export(base_sha: str, dest: Path) -> None:
    cache = Path(os.environ.get("SPRINT_CARDS_CACHE", Path.home() / ".cache" / "sprint-cards"))
    mirror = cache / "schema.git"
    cache.mkdir(parents=True, exist_ok=True)
    if not mirror.is_dir():
        subprocess.run(["git", "clone", "--mirror", "--quiet", SCHEMA_URL, str(mirror)], check=True)
    else:
        subprocess.run(["git", "-C", str(mirror), "fetch", "--quiet", "--all"], check=False)
    dest.mkdir(parents=True, exist_ok=True)
    archive = subprocess.run(["git", "-C", str(mirror), "archive", base_sha],
                             capture_output=True)
    if archive.returncode != 0:
        subprocess.run(["git", "clone", "--quiet", SCHEMA_URL, str(cache / "schema-full")], check=True)
        archive = subprocess.run(["git", "-C", str(cache / "schema-full"), "archive", base_sha],
                                 capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive.stdout, check=True)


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


def gate_command(done_when: str) -> str:
    """Adapt a card's DONE-WHEN to local toolchains.

    Cards were proven against a reference toolchain layout whose SDK paths
    may not exist here. Drop `env` assignments pointing at that layout and
    rediscover the same tools on PATH instead (GODOT, a JDK for JAVA_HOME,
    and a JUnit Platform Console jar for JUNIT_CONSOLE).
    """
    cmd = done_when.strip()
    if cmd.startswith("env "):
        tokens = cmd[4:].split()
        start = next((i for i, t in enumerate(tokens) if "=" not in t), len(tokens))
        kept = [t for t in tokens[:start] if "/opt/nova/" not in t]
        rest = tokens[start:]
        cmd = " ".join(kept + rest) if kept else " ".join(rest)
    env_bits = []
    godot = shutil.which("godot") or shutil.which("Godot")
    if godot:
        env_bits.append(f"GODOT={godot}")
    javac = shutil.which("javac")
    if javac:
        env_bits.append(f"JAVA_HOME={Path(javac).resolve().parent.parent}")
    junit = os.environ.get("JUNIT_CONSOLE", "")
    if not junit:
        for cand in [Path("/usr/share/java/junit-platform-console-standalone.jar"),
                     Path.home() / ".local/share/junit/junit-platform-console-standalone.jar"]:
            if cand.is_file():
                junit = str(cand)
                break
    if junit:
        env_bits.append(f"JUNIT_CONSOLE={junit}")
    if env_bits:
        cmd = "env " + " ".join(env_bits) + " " + cmd
    return cmd


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: run.sh <card> <solution-dir>", file=sys.stderr)
        return 2
    card_arg, solution_arg = sys.argv[1], Path(sys.argv[2]).resolve()
    card_path = Path(card_arg)
    if not card_path.is_file():
        card_path = ROOT / "cards" / (card_arg if card_arg.endswith(".md") else card_arg + ".md")
    if not card_path.is_file() or not solution_arg.is_dir():
        print(f"card {card_path} or solution {solution_arg} not found", file=sys.stderr)
        return 2
    meta = parse_card(card_path)
    lang, slot = meta["language"], meta["slot"]

    with tempfile.TemporaryDirectory(prefix="sprint-cards-run-") as td:
        candidate = Path(td) / "candidate"
        schema_export(meta["base_sha"], candidate)
        overlay(solution_arg, candidate)

        gate_cmd = gate_command(meta["done_when"])
        gate = subprocess.run(["/bin/sh", "-c", gate_cmd], cwd=candidate,
                              capture_output=True, text=True, timeout=900)
        sys.stdout.write(gate.stdout[-4000:])
        sys.stderr.write(gate.stderr[-4000:])

        score = subprocess.run([sys.executable, str(ROOT / "scoring" / "score.py"), lang, slot, str(candidate)],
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
