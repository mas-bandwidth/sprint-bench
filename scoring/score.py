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
does not compile against the driver, and a complete suite: every case
finished on its own. A case that exits 0 with no record at all
(missing-output) or with more than one complete record (duplicate-result),
a build or case killed by a signal (signal N), and a tool or runtime that
could not be started (missing-tool) hold the whole run with the cause and
the case named, whatever the other cases did. A timeout is its own category
and never a red, and so is an imposed limit: output past the scorer's limit (output-limit) holds. Every red prints REFEREE_RED=<case id>: <kind of failure>.

The build and cases run in separate Linux namespaces. The trusted scorer
retains the expectations, result files and final verdict on the host.
"""
from __future__ import annotations

import json
import os
import re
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
from tools.case_ledger import ledger_path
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


def diagnose(results: Path, plan_dir: Path, lang: str, slot: str, ledger: Path) -> None:
    """Per-case detail for a red verdict: which cases failed, and how."""
    sys.path.insert(0, str(ROOT / "tools"))
    import compare_cases
    import hook_cases
    case_list = hook_cases.case_list(lang, slot, ledger)
    rows = [(case.payload, case.expected) for case in case_list]
    manifest = json.loads((plan_dir / "plan.json").read_text(encoding="utf-8"))
    total = sum(1 for line in ledger.read_text().splitlines() if line.strip())
    hooks = sum(1 for case in case_list if case.source == "hook")
    print(f"diagnose: {len(rows)} scored cases ({len(rows) - hooks} from the ledger, which has {total} rows, "
          f"the rest smoke controls the judge skips; {hooks} hook cases from the scorer)")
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
        if exit_code != "0" and build_exit == "0":
            via = bridged(manifest)
            kind, detail = compare_cases.case_outcome(result, expected, via)
            err = (result / "stderr").read_bytes() if (result / "stderr").is_file() else b""
            # behind the line bridge, the driver's own exit status, as the bridge named it
            exit_code = compare_cases.driver_exit(exit_code, via, err)
            if kind in ("hold", "timeout"):
                print(f"{cid}: exit={exit_code} {kind}: {detail or 'ran out of time'}{stderr_tail}")
                continue
            if kind == "wrong" and exit_code == "0":
                print(f"{cid}: exit=0 {detail}: the line bridge could not read the driver's one reply{stderr_tail}")
                continue
        if exit_code != "0":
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


def referee_suite(results: Path, manifest: dict, lang: str, slot: str, ledger: Path):
    """The parent's own reading of every case: (verdict, cause). compare_cases.suite, plus one
    thing only the parent knows: a case that exited nonzero with an infrastructure signature on
    its stderr (a runtime or pinned dependency that is not installed) did not fail on its own."""
    sys.path.insert(0, str(ROOT / "tools"))
    import compare_cases
    import hook_cases
    case_list = hook_cases.case_list(lang, slot, ledger)
    ids = [case.id for case in case_list]
    if ids != [case["id"] for case in manifest["cases"]] or \
            manifest.get("case_list_sha256") != hook_cases.case_list_sha256(case_list):
        return "hold", "case list: the parent's case list is not the planned one", []
    rows = [(case.payload, case.expected) for case in case_list]
    verdict, cause, outcomes = compare_cases.suite(rows, results, bridged(manifest), ids)
    if verdict != "green":
        # a missing tool is named as such whatever else happened: it outranks a timeout
        # elsewhere in the suite, a red, and the plain missing-output of the same case
        for cid, what, detail in outcomes:
            if "exited " in detail:
                text = (results / cid / "stderr").read_bytes().decode("utf-8", "replace")
                signature = toolchains.infra_signature(text)
                if signature:
                    return "hold", f"missing-tool: {cid} {detail} with: {signature}", outcomes
    return verdict, cause, outcomes


def diagnostics(results: Path, outcomes, limit: int = 3, via_bridge: bool = False) -> str:
    """The candidate's own stderr for the cases that did not come out ok, so the reason a case
    held or failed is never lost (exit status and the tail of its stderr; never an expected value)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import compare_cases
    lines = []
    for cid, what, detail in outcomes:
        if what == "ok" or len(lines) >= limit:
            continue
        result = results / cid
        code = (result / "exit").read_text().strip() if (result / "exit").is_file() else "missing"
        err = (result / "stderr").read_bytes() if (result / "stderr").is_file() else b""
        if via_bridge:
            # the driver's own exit status, as the line bridge named it on its last line
            code = compare_cases.driver_exit(code, True, err)
        tail = err[-600:].decode("utf-8", "replace").strip()
        lines.append(f"REFEREE_DIAGNOSTIC {cid} exit={code} {what} {detail}" + (f"\n{tail}" if tail else ""))
    return "\n".join(lines) + ("\n" if lines else "")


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
        from tools.case_ledger import pin_problem
        held = pin_problem(ROOT.parent / "cards", ROOT, lang, slot) or toolchains.hold_reason(lang)
        if held:
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=" + held)
            return 2

        r = phase("stage")
        if r.returncode != 0:
            sys.stderr.write(f"stage failed ({r.returncode}):\n{r.stderr}")
            unsupported = re.search(r"^sprint-bench: (unsupported trial pair: .+)$", r.stderr, re.M)
            if unsupported:  # the trusted stage refused the pair (trial_other.go2_template_problem): a hold
                print("REFEREE_VERDICT=hold")
                print("REFEREE_HOLD=" + unsupported.group(1))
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
            print("REFEREE_TIMEOUT=build exceeded its time limit")
            return 3
        if b_trunc:
            # an imposed limit, never a failure: the build's output passed the scorer's limit
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=output-limit: the build passed the scorer's output limit")
            return 2
        sys.path.insert(0, str(ROOT / "tools"))
        import compare_cases
        build_state = compare_cases.exit_state(b_exit.strip())
        if build_state or (b_exit != "0\n" and toolchains.infra_signature(build_text)):
            # the build did not finish on its own: killed by a signal, or a tool is missing
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=build " + (toolchains.infra_signature(build_text) or build_state))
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
        final_ledger = staged / "ledger.jsonl"
        outcomes = []
        if b_exit != "0\n":
            own, own_cause = "red", "build: build-error (the candidate does not build against the driver)"
        else:
            own, own_cause, outcomes = referee_suite(results, manifest, lang, slot, final_ledger)
        if own != "green":
            sys.stderr.write(diagnostics(results, outcomes, via_bridge=bridged(manifest)))
        # Two readers must agree before anything but a hold is said: the staged judge (its exit
        # status and, for green, this run's nonce) and the parent's own reading of the results.
        if r.returncode == 0 and said_green:
            judge_said = "green"
        elif r.returncode == 1 and "phase failed" not in (r.stderr or ""):
            judge_said = "red"
        elif r.returncode == 5 and "SPRINT-CARDS-REFEREE-INCOMPLETE" in (r.stdout or "").splitlines():
            judge_said = "incomplete"
        else:
            # A judge that was killed, that is missing, that failed inside (it says "phase
            # failed"), or that exited 0 without the pass line for this run's nonce decided
            # nothing, whatever the case outputs look like: that is a hold.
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
        if judge_said == "green" and own == "green":
            print("REFEREE_VERDICT=green")
            return 0
        if own == "hold":
            # A case that did not finish on its own (killed, a missing tool, no record, more
            # than one record) holds the whole suite, whatever the other cases did: red is
            # only a complete suite with a wrong case.
            print("REFEREE_VERDICT=hold")
            print("REFEREE_HOLD=" + own_cause)
            if want_diagnose:
                diagnose(results, plan_dir, lang, slot, final_ledger)
            return 2
        if own == "timeout":
            print("REFEREE_VERDICT=timeout")
            print("REFEREE_TIMEOUT=" + own_cause)
            return 3
        if judge_said == "red" and own == "red":
            print("REFEREE_VERDICT=red")
            print("REFEREE_RED=" + own_cause)  # the case id and the kind of failure, never a value
            if want_diagnose:
                diagnose(results, plan_dir, lang, slot, final_ledger)
            if b_exit != "0\n":
                # the compiler's own words, kept with the verdict
                sys.stderr.write(f"REFEREE_DIAGNOSTIC build exit={b_exit.strip()} build-error\n"
                                 f"{(b_out + b_err).decode('utf-8', 'replace')[-2000:]}\n")
            if r.stderr:
                sys.stderr.write(r.stderr)
            return 1
        print("REFEREE_VERDICT=hold")
        if judge_said == "red" and own == "green":
            print("REFEREE_HOLD=the judge reported red but no failing build or case was witnessed")
        else:
            print(f"REFEREE_HOLD=the judge ({judge_said}) and the scorer's own reading ({own}) disagree")
        return 2

if __name__ == "__main__":
    sys.exit(main())
