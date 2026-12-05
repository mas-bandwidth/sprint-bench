"""Phases of the sprint-bench trial referee: stage, plan, judge. Candidate execution belongs to the runner (scoring/score.py)."""
import json
import os
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import compare_cases as comparator
import hook_cases


def directory(name):
    return Path(os.environ["SPRINT_BENCH_" + name])


def stage(lang, slot, staged):
    if not re.fullmatch(r"[a-z][a-z0-9]*", lang) or not re.fullmatch(r"[ptf][0-9]{2}-[a-z0-9-]+", slot):
        raise ValueError("invalid language or slot tag")
    if lang in {"zig", "odin"}:
        from trial_native import recipe
    elif lang in {"kotlin", "scala"}:
        from trial_jvm import recipe
    else:
        from trial_other import recipe
    build, launch = recipe(lang, slot, ROOT)
    from case_ledger import ledger_path
    ledger = ledger_path(ROOT, lang, slot)
    if lang == "go2":
        # a card that asks for rendered-template code is staged only when that code is scored
        from trial_other import go2_template_problem
        problem = go2_template_problem(ROOT, lang, slot, ledger)
        if problem:
            print("sprint-bench: " + problem, file=sys.stderr)  # names the pair only, never candidate data
            raise ValueError(problem)
    hook_cases.case_list(lang, slot, ledger)
    (staged / "tools").mkdir(exist_ok=True)
    shutil.copyfile(__file__, staged / "trial-driver.py")
    shutil.copyfile(ROOT / "run-referee.sh", staged / "run-referee.sh")
    (staged / "run-referee.sh").chmod(0o700)
    shutil.copyfile(ROOT / "tools/compare_cases.py", staged / "tools/compare_cases.py")
    # the one case list: the ledger's cases, then the scorer's own hook cases (tools/hook_cases.py)
    # hook_scripting_ext supplies the JS, Goose and Lobster schedule rows.
    for name in ("hook_cases", "hook_scripting_ext") + hook_cases.FAMILIES:
        if (ROOT / "tools" / f"{name}.py").is_file():
            shutil.copyfile(ROOT / "tools" / f"{name}.py", staged / "tools" / f"{name}.py")
    shutil.copyfile(ledger, staged / "ledger.jsonl")
    (staged / "commands.json").write_text(json.dumps({"build": build, "launch": launch}))


def plan(case_list, staged, output, lang, slot):
    commands = json.loads((staged / "commands.json").read_bytes())
    cases = []
    for case in case_list:
        filename = case.id + ".json"
        (output / filename).write_bytes(case.payload)
        cases.append({"id": case.id, "request": filename})
    # The JVM bridge specializes a bounded type inside its observation.
    compiles_type = lang in {"kotlin", "scala"} and slot in {"p03-ranged-int", "p06-strings-bytes"}
    compiles_type |= lang == "zig" and slot == "p06-strings-bytes"
    manifest = {
        "build": {"argv": commands["build"], "timeout_seconds": 240},
        "launch": {"argv": commands["launch"]},
        "cases": cases,
        "case_list_sha256": hook_cases.case_list_sha256(case_list),
        "max_request_bytes": comparator.LIMIT,
        "max_response_bytes": 512 * 1024,
        "case_timeout_seconds": 60 if compiles_type else 15,
    }
    (output / "plan.json").write_text(json.dumps(manifest, separators=(",", ":")))


def via_bridge(staged):
    launch = json.loads((staged / "commands.json").read_bytes())["launch"]
    return any("line_bridge.py" in str(arg) for arg in launch)


def judge(case_list, results, bridged=False, diagnose=False):
    """"green", "red" or "incomplete". Red is a complete suite with a wrong case; a build
    or case that did not finish on its own (killed, a missing tool, out of time, no
    record, more than one) is incomplete, never red."""
    build = results / "build"
    try:
        state = comparator.exit_state((build / "exit").read_text().strip())
        if state:
            return "incomplete"
        if (build / "truncated").read_bytes() != b"false\n":
            return "incomplete"  # an imposed output limit is never a failure
        if (build / "exit").read_bytes() != b"0\n":
            if diagnose:
                comparator.report_failure("build", "build failed", {"exit": "0", "truncated": False},
                                          result_status(build))
            return "red"
    except FileNotFoundError:
        return "incomplete"
    rows = [(case.payload, case.expected) for case in case_list]
    verdict, cause, outcomes = comparator.suite(rows, results, bridged, [case.id for case in case_list])
    if verdict == "red" and diagnose:
        index = next(i for i, (_, what, _) in enumerate(outcomes) if what == "wrong")
        comparator.report_failure(case_list[index].id, outcomes[index][2], rows[index][1], None)
    return {"green": "green", "red": "red"}.get(verdict, "incomplete")


def result_status(result):
    return {"exit": (result / "exit").read_text().strip(),
            "truncated": (result / "truncated").read_text().strip() == "true"}


def main():
    phase = os.environ["SPRINT_BENCH_REFEREE_PHASE"]
    if not all(os.environ.get("SPRINT_BENCH_TAG_" + key) for key in ("lang", "slot")):
        print("sprint-bench: missing lang or slot tag in brief header", file=sys.stderr)
        return 2
    slot = os.environ["SPRINT_BENCH_TAG_slot"]
    staged = directory("STAGED")
    if phase == "stage":
        stage(os.environ["SPRINT_BENCH_TAG_lang"], slot, staged)
        return 0
    rows = hook_cases.case_list(os.environ["SPRINT_BENCH_TAG_lang"], slot, staged / "ledger.jsonl")
    if phase == "plan":
        plan(rows, staged, directory("PLAN"), os.environ["SPRINT_BENCH_TAG_lang"], slot)
        return 0
    if phase != "judge":
        raise ValueError("unknown referee phase")
    planned = json.loads((directory("PLAN") / "plan.json").read_bytes())
    if planned.get("case_list_sha256") != hook_cases.case_list_sha256(rows) or \
            [c["id"] for c in planned["cases"]] != [case.id for case in rows]:
        raise ValueError("the judge's case list is not the planned one")
    said = judge(rows, directory("RESULTS"), via_bridge(staged), diagnose=sys.argv[1:] == ["--diagnose"])
    if said == "incomplete":
        print("SPRINT-CARDS-REFEREE-INCOMPLETE")
        return 5
    if said != "green":
        return 1
    nonce = directory("NONCE_FILE").read_bytes().removesuffix(b"\n")
    if not re.fullmatch(rb"[A-Za-z0-9_-]{1,128}", nonce):
        raise ValueError("invalid runner nonce")
    print("SPRINT-CARDS-REFEREE-PASS " + nonce.decode("ascii"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, TypeError, KeyError, OSError, RecursionError, comparator.InfrastructureError):
        # Never forward candidate output, expected answers, or a nonce on failure.
        print("sprint-bench: phase failed", file=sys.stderr)
        sys.exit(1)
