#!/usr/bin/env python3
"""Run one sprint-bench card end to end on a local machine.

  ./run.sh cards/<language>/<feature>.md <solution-dir>
  ./run.sh <language>/<feature> <solution-dir>

It exports the card's pinned BASE commit of mas-bandwidth/schema, overlays
the solution directory on it, runs the card's DONE-WHEN gate, then scores
the result against the slot's full case ledger with scoring/score.py. The
last line of output is a JSON result object. Exit status 0 means the gate
passed and the referee is green.

The verdict is one of pass, fail, hold and timeout. fail needs a witnessed,
named failure (judge_gate, and the referee's per-case comparison); a missing
toolchain, a dependency that would need the network, or any nonzero exit
without a named failure is a hold; a timeout is its own category.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import integrity  # noqa: E402
import toolchains  # noqa: E402
SCHEMA_URL = "https://github.com/mas-bandwidth/schema.git"


def panel_id() -> dict:
    """The panel this tree scores: its name and digest, for every result to carry.

    Raises ValueError when panel.json does not describe this tree exactly;
    nothing is scored against a panel that cannot be named.
    """
    import panel
    problem = panel.verify()
    if problem:
        raise ValueError("panel.json does not match this tree: " + problem)
    stored = panel.load()
    return {"panel": stored["panel"], "digest": stored["digest"]}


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
    # One Scala dependency cache for the harness, the gate and the referee,
    # and never the network: the gate's scala-cli and the referee's compiler
    # must resolve the same pinned artifacts (scoring/toolchains/scala-coursier.lock).
    env["COURSIER_CACHE"] = str(toolchains.coursier_cache())
    env["COURSIER_MODE"] = "offline"
    return env


GATE_RESULT = re.compile(r"^--- (PASS|FAIL|SKIP): (\S+) \(", re.M)
GATE_SIGNAL = re.compile(r"^signal: ", re.M)
GATE_BUILD_FAILED = re.compile(r"^FAIL\t\S+ \[build failed\]$", re.M)
GATE_NAMES = re.compile(r'-run "\^(\w+)\(\|NegativeControl\)\$"')


def gate_tests(done_when: str) -> list[str]:
    """The exact test names a card's DONE-WHEN runs."""
    m = GATE_NAMES.search(done_when)
    if not m:
        raise ValueError(f"DONE-WHEN names no TestSlot pair: {done_when}")
    return [m.group(1), m.group(1) + "NegativeControl"]


def judge_gate(done_when: str, returncode, output: str, timed_out: bool = False) -> tuple[str, str]:
    """Judge one gate run: ("pass" | "fail" | "hold" | "timeout", cause).

    A verdict needs a complete run: both of the card's tests, by exact name,
    each with exactly one terminal result. Anything short of that is a hold,
    and hold beats red. In order:

    - a timeout is its own category, never a failure;
    - any infrastructure signature in the output (a missing tool, a
      dependency download, a full disk) holds, whatever else the output says;
    - a gate that was killed, or ended on a signal, holds: its results are
      incomplete even when a `--- FAIL:` line was already printed;
    - two terminal results for one name hold; a `--- SKIP:` holds (a skip is
      never a pass, and it is not a witnessed failure either);
    - a test with no terminal result holds, with one exception: when no test
      ran at all because the candidate does not compile (`FAIL <package>
      [build failed]`), that is a red of its own kind, a build error;
    - with both results in: a `--- FAIL:` and a nonzero exit is a red (a
      test failure); two `--- PASS` and exit 0 is a pass; results that
      contradict the exit status hold.
    """
    if timed_out:
        return "timeout", "gate exceeded its time limit"
    infra = toolchains.infra_signature(output)
    if infra:
        return "hold", "gate infrastructure: " + infra
    if returncode is None or returncode < 0 or returncode >= 128 or GATE_SIGNAL.search(output):
        return "hold", f"gate did not finish (exit {returncode}, killed or ended on a signal): results incomplete"
    names = gate_tests(done_when)
    seen: dict[str, list[str]] = {n: [] for n in names}
    for status, name in GATE_RESULT.findall(output):
        if name in seen:
            seen[name].append(status)
    for name, results in seen.items():
        if len(results) > 1:
            return "hold", f"{name} has {len(results)} terminal results"
    skipped = [n for n in names if seen[n] == ["SKIP"]]
    if skipped:
        return "hold", "gate: --- SKIP: " + ", ".join(skipped) + " (a skip is not a pass and not a failure)"
    missing = [n for n in names if not seen[n]]
    if missing:
        if len(missing) == len(names) and returncode != 0 and GATE_BUILD_FAILED.search(output):
            return "fail", "gate build error: the candidate does not compile ([build failed])"
        return "hold", f"gate incomplete (exit {returncode}): no terminal result for " + ", ".join(missing)
    failed = [n for n in names if seen[n] == ["FAIL"]]
    if failed and returncode != 0:
        return "fail", "gate test failure: --- FAIL: " + ", ".join(failed)
    if not failed and returncode == 0:
        return "pass", ""
    return "hold", f"gate results contradict its exit status {returncode}"


REFEREE_MARKER = re.compile(r"^REFEREE_VERDICT=(.*)$", re.M)
REFEREE_EXIT = {"green": 0, "red": 1, "hold": 2, "timeout": 3}


def judge_referee(stdout: str, returncode) -> tuple[str, str]:
    """Read the referee's verdict: ("green" | "red" | "hold" | "timeout", cause).

    The referee's word counts only when it finished saying it: exactly one
    REFEREE_VERDICT line on stdout, naming a known verdict, and an exit
    status that matches it (green 0, red 1, hold 2, timeout 3). A green line
    followed by a kill, two different lines, or a green line with exit 2 is
    a hold, never a pass.
    """
    markers = REFEREE_MARKER.findall(stdout or "")
    if len(markers) == 1 and REFEREE_EXIT.get(markers[0]) == returncode:
        if markers[0] == "hold":
            why = re.search(r"^REFEREE_HOLD=(.+)$", stdout, re.M)
            return "hold", "referee infrastructure: " + (why.group(1) if why else "unnamed")
        return markers[0], ""
    return "hold", (f"referee did not end on one verdict matching its exit "
                    f"(verdict lines {markers}, exit {returncode})")


def combine(gate: str, referee: str) -> str:
    """One verdict from the gate's and the referee's: hold beats red, a
    witnessed red beats a timeout, and pass needs both sides."""
    sides = {gate, {"green": "pass", "red": "fail"}.get(referee, referee)}
    for verdict in ("hold", "fail", "timeout"):
        if verdict in sides:
            return verdict
    return "pass" if sides == {"pass"} else "hold"


def score_candidate(meta: dict, candidate: Path, diagnose: bool = False,
                    gate_timeout: float | None = 900, referee_timeout: float | None = 1800) -> dict:
    """Run a card's gate and referee on a prepared candidate tree and judge both."""
    lang, slot = meta["language"], meta["slot"]
    out = {"submission_sha256": integrity.submission_digest(candidate), "gate_exit": None, "gate": "hold", "referee": "not-run", "verdict": "hold", "cause": "",
           "gate_output": "", "referee_output": ""}
    held = toolchains.hold_reason(lang)
    if held:
        out["cause"] = held
        return out
    env = toolchain_env()
    try:
        gate = subprocess.run(["/bin/sh", "-c", meta["done_when"]], cwd=candidate, env=env,
                              capture_output=True, text=True, errors="replace", timeout=gate_timeout)
        out["gate_exit"] = gate.returncode
        out["gate_output"] = (gate.stdout or "") + (gate.stderr or "")
        out["gate"], cause = judge_gate(meta["done_when"], gate.returncode, out["gate_output"])
    except subprocess.TimeoutExpired:
        out["gate"], cause = judge_gate(meta["done_when"], None, "", timed_out=True)
    score_argv = [sys.executable, str(ROOT / "scoring" / "score.py")]
    if diagnose:
        score_argv.append("--diagnose")
    score_argv += [lang, slot, str(candidate)]
    try:
        score = subprocess.run(score_argv, env=env, capture_output=True, text=True,
                               errors="replace", timeout=referee_timeout)
        out["referee_output"] = (score.stdout or "") + (score.stderr or "")
        out["referee"], why = judge_referee(score.stdout or "", score.returncode)
        if why and out["gate"] != "hold":
            cause = why  # a referee hold decides the verdict; name it, not the gate's finding
    except subprocess.TimeoutExpired:
        out["referee"] = "timeout"
        if out["gate"] == "pass":
            cause = "referee exceeded its time limit"
    if out["referee"] == "red" and out["gate"] == "pass":
        # name the first witnessed failure when the referee printed its per-case lines
        first = re.search(r"^((?:build|case-\d+): (?!exit=0 ok).+)$", out["referee_output"], re.M)
        cause = "referee: " + (first.group(1)[:240] if first else "red (run with --diagnose for the case)")
    out["verdict"] = combine(out["gate"], out["referee"])
    out["cause"] = cause if out["verdict"] != "pass" else ""
    return out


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
    try:
        panel = panel_id()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="sprint-bench-run-") as td:
        candidate = Path(td) / "candidate"
        schema_export(meta["base_sha"], lang, candidate)
        overlay(solution_arg, candidate)

        scored = score_candidate(meta, candidate, diagnose=diagnose)
        sys.stdout.write(scored["gate_output"][-4000:])
        sys.stdout.write(scored["referee_output"])
        ledger = ROOT / "scoring" / "cases" / (slot + ".jsonl")
        cases = sum(1 for line in ledger.read_text().splitlines() if line.strip()) if ledger.is_file() else 0
        result = {
            "card": f"{lang}/{card_path.stem}",
            "attempt_id": uuid.uuid4().hex, "submission_sha256": scored["submission_sha256"],
            "score_verdict": scored["verdict"], "integrity": integrity.unassessed(),
            "slot": slot,
            "revision": int(meta.get("revision", 1)),
            "base": meta["base_sha"],
            "gate_exit": scored["gate_exit"],
            "gate": scored["gate"],
            "referee": scored["referee"],
            "cases": cases,
            "verdict": scored["verdict"],
            "cause": scored["cause"],
            "panel": panel["digest"],
        }
        print(json.dumps(result))
        return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
