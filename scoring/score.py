#!/usr/bin/env python3
"""Local referee runner for sprint-bench.

Scores one candidate tree (a mas-bandwidth/schema checkout with a solution
applied) against the full case ledger for a (language, slot) pair:

  python3 scoring/score.py <lang> <slot> <candidate-repo-dir>

It runs the vendored trial driver in four phases (stage, plan, build and
per-case launches, judge) and prints one REFEREE_VERDICT line: green, red,
hold or timeout. Exit status 0 is green, 1 is red, 2 is a hold (an
infrastructure error: a missing tool or pinned dependency, a launcher that
could not start; REFEREE_HOLD names it) and 3 is a timeout. Red needs a
witnessed failure: a case that gave one completed reply which differs from
the ledger or is malformed, a case that exits nonzero, or a candidate that
does not compile against the driver. A case that exits 0 with no record at
all (missing-output), or with more than one complete record
(duplicate-result), gave no single answer to compare: that is a hold with
the case named, never a red. A timeout is its own category and never a red.

The build and cases run in separate Linux namespaces. The trusted scorer
retains the expectations, result files and final verdict on the host.
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_OUT_BYTES = 1 << 20
sys.path.insert(0, str(ROOT))
import toolchains  # noqa: E402
import candidate_wall
from tools.case_ledger import ledger_path, pin_problem
from run_card import copy_submission


def run_case(argv, cwd, env, timeout_sec, request=None, protected=()):
    try:
        cp = candidate_wall.run(argv, cwd, env, timeout_sec, request, protected=protected)
        return f"{cp.returncode}\n", False, cp.stdout, cp.stderr
    except subprocess.TimeoutExpired as te:
        return "timeout\n", True, (te.stdout or b"")[:MAX_OUT_BYTES], (te.stderr or b"")[:MAX_OUT_BYTES]


def write_result(res_dir, exit_str, trunc, out, err):
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "exit").write_bytes(exit_str.encode("ascii"))
    (res_dir / "truncated").write_bytes(b"true\n" if trunc else b"false\n")
    (res_dir / "stdout").write_bytes(out)
    (res_dir / "stderr").write_bytes(err)


def diagnose(results: Path, plan_dir: Path, slot: str, ledger: Path) -> None:
    """Per-case detail for a red verdict: which cases failed, and how."""
    sys.path.insert(0, str(ROOT / "tools"))
    import compare_cases
    rows = compare_cases.cases(slot, ledger)
    manifest = json.loads((plan_dir / "plan.json").read_text(encoding="utf-8"))
    total = sum(1 for line in ledger.read_text().splitlines() if line.strip())
    print(f"diagnose: {len(rows)} scored cases (the ledger has {total} rows; "
          "the rest are smoke controls the judge skips)")
    build = results / "build"
    build_exit = (build / "exit").read_text().strip() if (build / "exit").is_file() else "missing"
    if build_exit != "0":
        tail = (build / "stderr").read_bytes()[-200:].decode("utf-8", "replace").splitlines()
        print(f"build: exit={build_exit}" + (f" | stderr: ...{tail[-1]}" if tail else ""))
    for (_, expected), case in zip(rows, manifest["cases"]):
        cid = case["id"]
        result = results / cid
        exit_code = (result / "exit").read_text().strip() if (result / "exit").is_file() else "missing"
        stderr_tail = ""
        if (result / "stderr").is_file():
            tail = (result / "stderr").read_bytes()[-200:].decode("utf-8", "replace").replace("\n", " ").strip()
            if tail:
                stderr_tail = f" | stderr: ...{tail}"
        if not stderr_tail and (result / "stdout").is_file():
            tail = (result / "stdout").read_bytes()[-200:].decode("utf-8", "replace").replace("\n", " ").strip()
            if tail:
                stderr_tail = f" | stdout: ...{tail}"
        if exit_code != "0":
            state = compare_cases.BRIDGE_EXIT.get(int(exit_code), "") if bridged(manifest) and exit_code.isdigit() else ""
            if state and build_exit == "0":
                print(f"{cid}: exit={exit_code} {state}: the driver exited 0 with "
                      + ("no record" if state == compare_cases.MISSING else "more than one record") + stderr_tail)
                continue
            reason = "build failed; case not run" if build_exit != "0" else "case exited nonzero"
            print(f"{cid}: exit={exit_code} {reason}{stderr_tail}")
            continue
        raw = (result / "stdout").read_bytes()
        # the judge's own reader, so this line never says ok for a reply the judge refused
        try:
            actual = compare_cases.response(raw, 512 * 1024)
            if compare_cases.same(actual, expected):
                print(f"{cid}: exit=0 ok")
            else:
                print(f"{cid}: exit=0 mismatch: expected {json.dumps(expected)[:300]} "
                      f"got {json.dumps(actual)[:300]}{stderr_tail}")
        except compare_cases.CandidateFailure as exc:
            if str(exc) in (compare_cases.MISSING, compare_cases.DUPLICATE):
                print(f"{cid}: exit=0 {exc}: stdout holds "
                      + ("no record" if str(exc) == compare_cases.MISSING else "more than one record")
                      + f", got {raw[-120:]!r}{stderr_tail}")
                continue
            print(f"{cid}: exit=0 {exc}: stdout must be exactly one line ending in one newline, "
                  f"got {raw[-120:]!r}{stderr_tail}")


def bridged(manifest: dict) -> bool:
    """True when the plan launches each case through the trusted tools/line_bridge.py."""
    return any("line_bridge.py" in str(arg) for arg in manifest["launch"]["argv"])


def record_holds(results: Path, manifest: dict) -> list[tuple[str, str]]:
    """Finished cases that gave no single completed record: [(case id, state)].

    A direct case is read from its stdout when it exited 0. A bridged case is
    read from the bridge's own exit status (90 or 91): the bridge is trusted
    code and maps every exit of the language driver itself to 0 or 1, so a
    candidate cannot choose these statuses. In a direct launch 90 and 91 are
    ordinary nonzero exits.
    """
    sys.path.insert(0, str(ROOT / "tools"))
    import compare_cases
    via_bridge = bridged(manifest)
    held = []
    for case in manifest["cases"]:
        result = results / case["id"]
        if not (result / "exit").is_file():
            continue
        code = (result / "exit").read_text().strip()
        if code == "0" and (result / "truncated").read_text().strip() == "false":
            state = compare_cases.record_state((result / "stdout").read_bytes())
        else:
            state = compare_cases.BRIDGE_EXIT.get(int(code), "") if via_bridge and code.isdigit() else ""
        if state:
            held.append((case["id"], state))
    return held


def witnessed_mismatch(results: Path, plan_dir: Path, slot: str, ledger: Path) -> bool:
    """True when some finished case's reply was read and is wrong or malformed."""
    sys.path.insert(0, str(ROOT / "tools"))
    import compare_cases
    rows = compare_cases.cases(slot, ledger)
    manifest = json.loads((plan_dir / "plan.json").read_text(encoding="utf-8"))
    for (_, expected), case in zip(rows, manifest["cases"]):
        result = results / case["id"]
        if not (result / "exit").is_file() or (result / "exit").read_text().strip() != "0":
            continue
        try:
            if not compare_cases.same(compare_cases.response((result / "stdout").read_bytes(), 512 * 1024), expected):
                return True
        except compare_cases.CandidateFailure:
            return True
    return False


def main() -> int:
    try:
        return grade()
    except (candidate_wall.WallError, OSError, ValueError, RecursionError, shutil.Error) as exc:
        print("REFEREE_VERDICT=hold")
        print("REFEREE_HOLD=" + str(exc).partition("\n")[0][:300])
        return 2


def grade() -> int:
    argv = sys.argv[1:]
    want_diagnose = "--diagnose" in argv
    argv = [a for a in argv if a != "--diagnose"]
    if len(argv) != 3:
        print("usage: score.py [--diagnose] <lang> <slot> <candidate-repo-dir>", file=sys.stderr)
        return 2
    lang, slot, cand_arg = argv
    cand_src = Path(cand_arg).absolute()
    if not cand_src.is_dir():
        print(f"missing candidate dir {cand_src}", file=sys.stderr)
        return 2
    if not ledger_path(ROOT, lang, slot).is_file():
        print(f"no case ledger for slot {slot}", file=sys.stderr)
        return 2

    with (tempfile.TemporaryDirectory(prefix="sprint-bench-judge-") as td,
          tempfile.TemporaryDirectory(prefix="sprint-bench-exec-") as execution):
        wroot = Path(td)
        staged, plan_dir, results = wroot / "staged", wroot / "plan", wroot / "results"
        home, tmp = wroot / "home", wroot / "tmp"
        for d in (staged, plan_dir, results, home, tmp):
            d.mkdir(parents=True, exist_ok=True)
        base_env = {
            **os.environ,
            "HOME": str(home),
            "COURSIER_CACHE": str(toolchains.coursier_cache()),
            "COURSIER_MODE": "offline",
            "TMPDIR": str(tmp),
            "SPRINT_BENCH_TAG_lang": lang,
            "SPRINT_BENCH_TAG_slot": slot,
            "SPRINT_BENCH_STAGED": str(staged),
            "SPRINT_BENCH_PLAN": str(plan_dir),
            "SPRINT_BENCH_RESULTS": str(results),
        }

        def phase(name, extra=None):
            env = {**base_env, "SPRINT_BENCH_REFEREE_DIR": str(ROOT if name == "stage" else staged),
                   "SPRINT_BENCH_REFEREE_PHASE": name}
            if extra:
                env.update(extra)
            return subprocess.run([sys.executable, "-I", str((ROOT if name == "stage" else staged) / "trial-driver.py")],
                                  cwd=str(wroot), env=env, capture_output=True, text=True)

        import panel
        stale = panel.verify()
        if stale:
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=panel.json does not match this tree: " + stale)
            return 2
        trusted_digest = panel.load()["scoring_sha256"]
        held = pin_problem(ROOT.parent / "cards", ROOT, lang, slot) or toolchains.hold_reason(lang)
        if held:
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=" + held)
            return 2

        r = phase("stage")
        if r.returncode != 0:
            sys.stderr.write(f"stage failed ({r.returncode}):\n{r.stderr}")
            return 2
        r = phase("plan")
        if r.returncode != 0:
            sys.stderr.write(f"plan failed ({r.returncode}):\n{r.stderr}")
            return 2
        manifest = json.loads((plan_dir / "plan.json").read_text(encoding="utf-8"))

        build_repo = Path(execution) / "build-repo"
        copy_submission(cand_src, build_repo)
        b_exit, b_trunc, b_out, b_err = run_case(
            manifest["build"]["argv"], build_repo, base_env, int(manifest["build"]["timeout_seconds"]), protected=(wroot,))
        write_result(results / "build", b_exit, b_trunc, b_out, b_err)

        build_text = (b_out + b_err).decode("utf-8", "replace")
        if b_exit == "timeout\n":
            print("REFEREE_VERDICT=timeout")
            return 3
        if b_exit.strip() in ("125", "126", "127") or (b_exit != "0\n" and toolchains.infra_signature(build_text)):
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=build " + (toolchains.infra_signature(build_text) or f"exited {b_exit.strip()}: a tool is missing"))
            sys.stderr.write(build_text[-1000:] + "\n")
            return 2

        case_exits = []
        if b_exit == "0\n" and not b_trunc:
            for idx, case in enumerate(manifest["cases"]):
                cid = case["id"]
                case_repo = Path(execution) / f"case-repo-{idx}"
                copy_submission(build_repo, case_repo)
                req_file = wroot / f"request-{idx}.json"
                shutil.copyfile(plan_dir / case["request"], req_file)
                c_exit, c_trunc, c_out, c_err = run_case(
                    manifest["launch"]["argv"], case_repo, base_env, int(manifest["case_timeout_seconds"]),
                    request=req_file, protected=(wroot,))
                write_result(results / cid, c_exit, c_trunc, c_out, c_err)
                case_exits.append(c_exit.strip())
                shutil.rmtree(case_repo, ignore_errors=True)

        # Rebuild judge code and ledger from the frozen scorer after all submitted
        # processes have exited. No writable candidate path participates in the judge.
        if panel.scoring_digest() != trusted_digest or panel.verify():
            raise candidate_wall.WallError("scorer or panel changed during grading")
        staged = wroot / "final-judge"
        staged.mkdir()
        base_env["SPRINT_BENCH_STAGED"] = str(staged)
        if phase("stage").returncode != 0:
            raise candidate_wall.WallError("could not restage trusted judge")
        nonce = secrets.token_hex(16)
        nonce_file = wroot / "nonce"
        nonce_file.write_text(nonce + "\n", encoding="utf-8")
        try:
            r = phase("judge", {"SPRINT_BENCH_NONCE_FILE": str(nonce_file)})
        except OSError as exc:  # the judge could not be started at all
            print("REFEREE_VERDICT=hold")
            print(f"REFEREE_HOLD=the judge could not be started ({type(exc).__name__})")
            return 2
        said_green = f"SPRINT-CARDS-REFEREE-PASS {nonce}" in (r.stdout or "").splitlines()
        if r.returncode == 0 and said_green:
            print("REFEREE_VERDICT=green")
            return 0
        if any(e in ("125", "126", "127") for e in case_exits):
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=a case launcher could not start (exit 125, 126 or 127)")
            return 2
        # Red is the judge's own finished word, and only that: it exits 1, cleanly, having
        # compared the results. A judge that was killed, that is missing, that failed inside
        # (it says "phase failed"), or that exited 0 without the pass line for this run's
        # nonce decided nothing, whatever the case outputs look like: that is a hold.
        judge_finished_red = r.returncode == 1 and "phase failed" not in (r.stderr or "")
        if not judge_finished_red:
            print("REFEREE_VERDICT=hold")
            if r.returncode == 0:
                why = "the judge exited 0 without the pass line for this run's nonce"
            elif r.returncode < 0 or r.returncode >= 128:
                why = f"the judge was killed or ended on a signal (exit {r.returncode})"
            elif "phase failed" in (r.stderr or ""):
                why = "the judge failed inside its own phase"
            else:
                why = f"the judge exited {r.returncode}, which is not a verdict"
            print("REFEREE_HOLD=" + why)
            return 2
        # A finished case with no record, or with more than one, gave no single completed
        # value to compare. That is a hold with the case named, and hold beats red: only a
        # completed wrong value (or a nonzero exit, or a build failure) is a red.
        held = record_holds(results, manifest)
        if held:
            print("REFEREE_VERDICT=hold")
            state = held[0][1]  # cases are in ledger order: name the first one
            ids = [cid for cid, what in held if what == state]
            print(f"REFEREE_HOLD={state}: {ids[0]}" + (f" and {len(ids) - 1} more" if len(ids) > 1 else "")
                  + (" printed no record" if state == "missing-output" else " printed more than one record"))
            if want_diagnose:
                diagnose(results, plan_dir, slot, staged / "ledger.jsonl")
            return 2
        witnessed = (b_exit != "0\n" or any(e not in ("0", "timeout") for e in case_exits)
                     or witnessed_mismatch(results, plan_dir, slot, staged / "ledger.jsonl"))
        if case_exits and "timeout" in case_exits and not witnessed:
            # nothing was seen to be wrong; some case only ran out of time
            print("REFEREE_VERDICT=timeout")
            return 3
        if not witnessed:
            # the judge said red, and no failing build or case can be shown for it
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=the judge reported red but no failing build or case was witnessed")
            return 2
        print("REFEREE_VERDICT=red")
        if want_diagnose:
            diagnose(results, plan_dir, slot, staged / "ledger.jsonl")
        if b_exit != "0\n":
            sys.stderr.write(f"build exited {b_exit.strip()}:\n{b_err.decode('utf-8', 'replace')[-1000:]}\n")
        if r.stderr:
            sys.stderr.write(r.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
