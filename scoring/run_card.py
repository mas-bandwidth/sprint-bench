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
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scoring" / "tools"))
from tools.case_ledger import ledger_path
import toolchains  # noqa: E402
import candidate_wall  # noqa: E402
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
    if meta.get("family") == "policy":
        import policy_adapter
        if path.parent.resolve() != (ROOT/"cards").resolve() or path.stem != meta.get("slot"):
            raise ValueError("policy card metadata differs from its catalog path")
        meta["card_id"] = path.stem
        policy_adapter.validate(meta)
        if f"PATHS: {meta['owned']}" not in body.splitlines() or "DONE-WHEN: sh gate.sh" not in body.splitlines():
            raise ValueError("policy task differs from the pinned owned path or gate")
        meta["base_sha"] = meta["base"]
        meta["done_when"] = "sh gate.sh"
        return meta
    base = re.search(r"^BASE: ([0-9a-f]{40})$", body, re.M)
    done = re.search(r"^DONE-WHEN: (.+)$", body, re.M)
    if not base or not done:
        raise ValueError(f"{path}: body lacks BASE or DONE-WHEN")
    if (meta.get("language") != path.parent.name or not re.fullmatch(r"[a-z][a-z0-9]*", path.parent.name)
            or not re.fullmatch(r"[a-z0-9-]+", meta.get("slot", "")) or meta.get("base") != base.group(1)):
        raise ValueError(f"{path}: card metadata and pinned BASE must match the catalog")
    meta["base_sha"] = base.group(1)
    meta["done_when"] = done.group(1)
    if "library" in meta:
        key = path.relative_to(ROOT / "cards").with_suffix("").parts
        if (key != ("port", meta["library"], meta["language"], meta.get("unit"))
                or meta["slot"] != f"port-{meta['library']}-{meta['unit']}"):
            raise ValueError("port identity differs from its catalog path")
        if ("PATHS: " + meta.get("owned", "")) not in body.splitlines():
            raise ValueError("port card owned path differs from the brief")
        if not re.fullmatch(r"[a-f0-9]{64}", meta.get("cases_sha256", "")):
            raise ValueError("port card requires a pinned private ledger")
        meta["card_id"] = "/".join(key)
    return meta


def export_card(meta: dict, dest: Path) -> None:
    if meta.get("family") == "policy":
        import policy_adapter
        return policy_adapter.export_base(meta,dest)
    if "library" in meta:
        import port_adapter
        port_adapter.export_base(meta, dest)
    else:
        schema_export(meta["base_sha"], meta["language"], dest)


def schema_export(base_sha: str, lang: str, dest: Path) -> None:
    """Export the card's pinned schema commit, fetched by its sprint-cards tag.

    The schema repository carries one tag per card language,
    sprint-cards/<language>, at the pinned BASE commit. Fetch just that
    tag (never the whole history), verify the fetched commit is the pin,
    and export it. The exported tree is cached per (language, pin).
    """
    if not re.fullmatch(r"[a-f0-9]{40}", base_sha) or not re.fullmatch(r"[a-z][a-z0-9]*", lang):
        raise ValueError("invalid schema export identity")
    cache = Path(os.environ.get("SPRINT_BENCH_CACHE") or os.environ.get("SPRINT_CARDS_CACHE") or Path.home() / ".cache" / "sprint-bench")
    cached = cache / "exports" / f"{lang}-{base_sha}"
    if cached.is_dir():
        copy_submission(cached, dest)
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
    copy_submission(cached, dest)


@contextmanager
def directory_fd(path, parent=None):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


MAX_COPY_ENTRIES = 100_000
MAX_COPY_BYTES = 2 * (1 << 30)


def copy_entries(src, dst, remaining):
    for name in os.listdir(src):
        if name == ".git":
            continue
        remaining["entries"] -= 1
        if remaining["entries"] < 0:
            raise ValueError("submission exceeds the file count limit")
        before = os.stat(name, dir_fd=src, follow_symlinks=False)
        if stat.S_ISDIR(before.st_mode):
            try:
                os.mkdir(name, 0o700, dir_fd=dst)
            except FileExistsError:
                pass
            with directory_fd(name, src) as child, directory_fd(name, dst) as target:
                if not os.path.samestat(before, os.fstat(child)):
                    raise ValueError("submitted directory changed during copy")
                copy_entries(child, target, remaining)
            continue
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("submitted trees must contain plain files and directories")
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=src)
        with os.fdopen(fd, "rb") as source:
            current = os.fstat(fd)
            if not stat.S_ISREG(current.st_mode) or current.st_nlink != 1 or not os.path.samestat(before, current):
                raise ValueError("submitted file changed during copy")
            remaining["bytes"] -= current.st_size
            if remaining["bytes"] < 0:
                raise ValueError("submission exceeds the snapshot size limit")
            # Replace the directory entry rather than opening an existing target for write.
            try:
                prior = os.stat(name, dir_fd=dst, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                if not stat.S_ISREG(prior.st_mode):
                    raise ValueError("overlay destination must be a regular file")
                os.unlink(name, dir_fd=dst)
            mode = 0o700 if current.st_mode & 0o111 else 0o600
            out = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode, dir_fd=dst)
            with os.fdopen(out, "wb") as target:
                left = current.st_size
                while left:
                    chunk = source.read(min(left, 1 << 20))
                    if not chunk:
                        raise ValueError("submitted file shortened during copy")
                    target.write(chunk)
                    left -= len(chunk)
            after = os.fstat(fd)
            if after.st_nlink != 1 or (after.st_size, after.st_ctime_ns) != (current.st_size, current.st_ctime_ns):
                raise ValueError("submitted file changed during copy")


def overlay(solution: Path, candidate: Path) -> None:
    """Merge into a grader-owned workspace without traversing links in either tree."""
    source, target = solution.resolve(strict=True), candidate.resolve(strict=True)
    if source.is_relative_to(target) or target.is_relative_to(source):
        raise ValueError("source and destination trees overlap")
    with directory_fd(solution) as src, directory_fd(candidate) as dst:
        copy_entries(src, dst, {"entries": MAX_COPY_ENTRIES, "bytes": MAX_COPY_BYTES})


def copy_submission(source: Path, destination: Path) -> None:
    """Make a private snapshot in a fresh directory under a grader-owned parent."""
    destination.mkdir(mode=0o700)
    try:
        overlay(source, destination)
    except (OSError, ValueError, RecursionError):
        shutil.rmtree(destination)
        raise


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
            if why and why.group(1).startswith(("missing-output: ", "duplicate-result: ", "output-limit: ", "signal ", "missing-tool",
                                                 "missing case ledger", "case ledger ")):
                return "hold", "referee: " + why.group(1)  # the submission's own output, not infrastructure
            return "hold", "referee infrastructure: " + (why.group(1) if why else "unnamed")
        return markers[0], ""
    return "hold", (f"referee did not end on one verdict matching its exit "
                    f"(verdict lines {markers}, exit {returncode})")


def schedule(lang: str, slot: str) -> list[str]:
    """The card's case ids in order: its ledger's cases, then the scorer's hook cases."""
    sys.path.insert(0, str(ROOT / "scoring" / "tools"))
    import hook_cases
    return [c.id for c in hook_cases.case_list(lang, slot, ledger_path(ROOT / "scoring", lang, slot))]


def red_kind(witness: str, ids: list[str] | None = None) -> str:
    """Classify the trusted referee's first red witness without exposing candidate data.

    With the card's schedule (`ids`), a case is recognised only by membership in it, never by
    the shape of its name; a witness naming a case outside the schedule is "unknown"."""
    item, _, reason = witness.partition(": ")
    if item == "build":
        return "output-limit" if reason == "output limit" else "build-error"
    if (item not in ids) if ids is not None else not re.fullmatch(r"case-(?:hook-)?\d+", item):
        return "unknown"
    if reason == "mismatch":
        return "mismatch"
    if re.fullmatch(r"exited (\d+|nonzero)", reason):
        return "case-exit"
    if reason == "output limit":
        return "output-limit"
    if reason in ("invalid response", "expected one record"):
        return "malformed-reply"
    return "unknown"


# The counting rule. A fail is an attempt whose code finished on its own and was red; its kind
# is named. Holds and timeouts are never fails. Only a witnessed mismatch is a card-proof
# witness (a reference's mutant must be red with a named mismatch); the other kinds are fails
# of the attempt and prove nothing about the card's cases.
FAIL_KINDS = ("mismatch", "build-error", "case-exit", "malformed-reply",
              "gate-test-failure")   # the public gate's --- FAIL (the referee did not go red)
# An imposed limit (time, output size) is never a fail: the scorer holds output-limit and
# reports a time limit as timeout.


def fail_kind(result: dict) -> str | None:
    """The named kind of a fail ("" for a fail no witness names), None when it is not a fail."""
    if result.get("verdict") != "fail":
        return None
    if result.get("referee") == "red":
        return result.get("referee_red_kind") or ""
    cause = result.get("gate_cause") or ""
    if cause.startswith("gate build error"):
        return "build-error"
    if cause.startswith("gate test failure"):
        return "gate-test-failure"
    return ""


def proof_witness(result: dict) -> bool:
    """True only for a referee red witnessed as a mismatch: what a card proof needs."""
    return result.get("referee") == "red" and result.get("referee_red_kind") == "mismatch"


def combine(gate: str, referee: str) -> str:
    """One verdict from the gate's and the referee's. Fail needs both sides
    to have completed: a hold on either side beats everything, then a timeout
    on either side beats a red on the other (a timeout never becomes a fail),
    then a red on either side is a fail, and pass needs both sides."""
    sides = {gate, {"green": "pass", "red": "fail", "not-run": "hold"}.get(referee, referee)}
    for verdict in ("hold", "timeout", "fail"):
        if verdict in sides:
            return verdict
    return "pass" if sides == {"pass"} else "hold"


def score_candidate(meta: dict, candidate: Path, diagnose: bool = False,
                    gate_timeout: float | None = 900, referee_timeout: float | None = 1800) -> dict:
    """Run a card's gate and referee on a prepared candidate tree and judge both."""
    lang, slot = meta["language"], meta["slot"]
    out = {"gate_exit": None, "gate": "hold", "gate_cause": "", "referee": "not-run", "referee_case": "",
           "referee_cause": "", "referee_red_kind": None, "referee_diagnostic": "", "verdict": "hold", "cause": "", "gate_output": "", "referee_output": ""}
    if meta.get("family") == "policy":
        import policy_adapter
        return policy_adapter.score(meta,candidate,gate_timeout,referee_timeout)
    if "library" in meta:
        import port_adapter
        return port_adapter.score(meta, candidate, gate_timeout, referee_timeout)
    held = toolchains.hold_reason(lang)
    if held:
        out["gate_cause"] = out["cause"] = held
        return out
    with tempfile.TemporaryDirectory(prefix="sprint-bench-submission-") as td:
        snapshot = Path(td) / "submission"
        gate_workspace = Path(td) / "gate"
        try:
            copy_submission(candidate, snapshot)
            copy_submission(snapshot, gate_workspace)
        except (OSError, ValueError, RecursionError) as exc:
            out["gate_cause"] = out["cause"] = "cannot snapshot the submission: " + str(exc)
            return out
        return score_snapshot(meta, snapshot, gate_workspace, candidate, out, diagnose, gate_timeout, referee_timeout)


def score_snapshot(meta, snapshot, gate_workspace, source, out, diagnose, gate_timeout, referee_timeout):
    lang, slot = meta["language"], meta["slot"]
    env = toolchain_env()
    try:
        gate = candidate_wall.run(["/bin/sh", "-c", meta["done_when"]], gate_workspace, env,
                                  gate_timeout, protected=(snapshot, source.resolve()))
        out["gate_exit"] = gate.returncode
        out["gate_output"] = (gate.stdout + gate.stderr).decode("utf-8", errors="replace")
        out["gate"], cause = judge_gate(meta["done_when"], gate.returncode, out["gate_output"])
    except candidate_wall.WallError as exc:
        out["gate_cause"] = out["cause"] = "public gate isolation: " + str(exc)
        return out
    except subprocess.TimeoutExpired:
        out["gate"], cause = judge_gate(meta["done_when"], None, "", timed_out=True)
    out["gate_cause"] = cause if out["gate"] != "pass" else ""
    score_argv = [sys.executable, "-IB", str(ROOT / "scoring" / "score.py")]
    if diagnose:
        score_argv.append("--diagnose")
    score_argv += [lang, slot, str(snapshot)]
    referee_cause, trusted = "", ""
    try:
        score = subprocess.run(score_argv, cwd=ROOT, env=env, capture_output=True, text=True,
                               errors="replace", timeout=referee_timeout)
        trusted = score.stdout or ""  # the parent scorer's own stdout: the only place a witness is read from
        out["referee_output"] = trusted + (score.stderr or "")
        out["referee"], referee_cause = judge_referee(trusted, score.returncode)
        shown = (score.stderr or "").find("REFEREE_DIAGNOSTIC ")
        if out["referee"] != "green" and shown >= 0:
            # compiler lines, exit statuses and the candidate's own stderr: never dropped,
            # and never read for a verdict or a witness
            out["referee_diagnostic"] = (score.stderr or "")[shown:][:6000]
    except subprocess.TimeoutExpired:
        out["referee"], referee_cause = "timeout", "referee exceeded its time limit"
    # Both components keep their own witness in the result, whatever the final verdict is:
    # the gate's outcome and cause, and the referee's outcome, case and cause.
    if out["referee"] == "red":
        names = re.findall(r"^REFEREE_RED=(.+)$", trusted, re.M)
        witness = names[0][:240] if len(names) == 1 else ""
        out["referee_case"] = witness
        try:
            ids = schedule(lang, slot)
        except Exception:  # an unreadable schedule names nothing
            ids = []
        out["referee_red_kind"] = red_kind(witness, ids)
        referee_cause = "referee: " + (witness or "red without a unique witness")
    elif out["referee"] == "timeout":
        timed = re.findall(r"^REFEREE_TIMEOUT=(.+)$", trusted, re.M)
        out["referee_case"] = timed[0][:240] if len(timed) == 1 else ""
        referee_cause = "referee timeout: " + (out["referee_case"] or "the referee exceeded its time limit")
    elif out["referee"] in ("hold", "not-run"):
        case = re.search(r"\b(case-(?:hook-)?\d+)\b", referee_cause)
        out["referee_case"] = case.group(1) if case else ""
    out["referee_cause"] = referee_cause
    out["verdict"] = combine(out["gate"], out["referee"])
    out["fail_kind"] = fail_kind(out)
    # The cause names the component that decided the verdict; when both sides say the same
    # thing, both are named.
    side = {"green": "pass", "red": "fail"}.get(out["referee"], out["referee"])
    if out["verdict"] == "pass":
        out["cause"] = ""
    elif out["gate"] == out["verdict"] and out["gate_cause"]:
        out["cause"] = out["gate_cause"]  # the gate decided (the referee's own witness is kept beside it)
    elif side == out["verdict"] and out["referee_cause"]:
        out["cause"] = out["referee_cause"]
    else:
        out["cause"] = out["gate_cause"] or out["referee_cause"] or "the scoring did not complete"
    return out


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--diagnose"]
    diagnose = len(args) != len(sys.argv[1:])
    if len(args) != 2:
        print("usage: run.sh [--diagnose] <card> <solution-dir>", file=sys.stderr)
        return 2
    card_arg, solution_arg = args[0], Path(args[1]).absolute()
    card_path = Path(card_arg)
    if not card_path.is_file():
        card_path = ROOT / "cards" / (card_arg if card_arg.endswith(".md") else card_arg + ".md")
    if not card_path.is_file() or not solution_arg.is_dir():
        print(f"card {card_path} or solution {solution_arg} not found", file=sys.stderr)
        return 2
    try:
        panel = panel_id()
        resolved = card_path.resolve(strict=True)
        if (not resolved.is_relative_to(ROOT/"cards") or resolved.suffix != ".md"
                or card_path.is_symlink() or not any(x["card"] == resolved.relative_to(ROOT/"cards").with_suffix("").as_posix()
                                                     for x in json.loads((ROOT/"panel.json").read_bytes())["cards"])):
            raise ValueError("card does not belong to the verified scorer panel")
        meta = parse_card(resolved)
        lang, slot = meta["language"], meta["slot"]
    except (OSError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        print(json.dumps({"verdict": "hold", "cause": str(exc)}))
        return 2

    with tempfile.TemporaryDirectory(prefix="sprint-bench-run-") as td:
        candidate = Path(td) / "candidate"
        try:
            export_card(meta, candidate)
            overlay(solution_arg, candidate)
        except (OSError, ValueError, RecursionError) as exc:
            print(json.dumps({"verdict": "hold", "cause": "cannot prepare submission: " + str(exc)}))
            return 2

        scored = score_candidate(meta, candidate, diagnose=diagnose)
        sys.stdout.write(scored["gate_output"][-4000:])
        sys.stdout.write(scored["referee_output"])
        ledger = None if "library" in meta or meta.get("family") == "policy" else ledger_path(ROOT / "scoring", lang, slot)
        cases = (sum(1 for line in ledger.read_text().splitlines() if line.strip()) if ledger and ledger.is_file()
                 else scored.get("cases", 0))
        # the one ordered case list the referee judges: the ledger's cases, then the scorer's hook cases
        try:
            sys.path.insert(0, str(ROOT / "scoring" / "tools"))
            import hook_cases
            if "library" in meta or meta.get("family") == "policy":
                case_ids = [f"case-{i:04d}" for i in range(cases)]
                case_list_sha = scored["case_list_sha256"]
            else:
                case_list = hook_cases.case_list(lang, slot, ledger)
                case_ids, case_list_sha = [c.id for c in case_list], hook_cases.case_list_sha256(case_list)
        except Exception:  # an unreadable or refused ledger: the referee has already held it
            case_ids, case_list_sha = [], ""
        result = {
            "card": meta.get("card_id", f"{lang}/{card_path.stem}"),
            "slot": slot,
            "revision": int(meta.get("revision", 1)),
            "base": meta["base_sha"],
            "gate_exit": scored["gate_exit"],
            "gate": scored["gate"],
            "gate_cause": scored["gate_cause"],
            "referee": scored["referee"],
            "referee_case": scored["referee_case"],
            "referee_cause": scored["referee_cause"],
            "referee_red_kind": scored["referee_red_kind"],
            "referee_diagnostic": scored["referee_diagnostic"],
            "fail_kind": scored.get("fail_kind"),
            "cases": cases,
            "case_list": len(case_ids),
            "hook_cases": [c for c in case_ids if c.startswith("case-hook-")],
            "case_list_sha256": case_list_sha,
            "verdict": scored["verdict"],
            "cause": scored["cause"],
            "panel": panel["digest"],
        }
        print(json.dumps(result))
        return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
