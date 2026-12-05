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
    comparator.cases(slot, ledger)
    (staged / "tools").mkdir(exist_ok=True)
    shutil.copyfile(__file__, staged / "trial-driver.py")
    shutil.copyfile(ROOT / "run-referee.sh", staged / "run-referee.sh")
    (staged / "run-referee.sh").chmod(0o700)
    shutil.copyfile(ROOT / "tools/compare_cases.py", staged / "tools/compare_cases.py")
    shutil.copyfile(ledger, staged / "ledger.jsonl")
    (staged / "commands.json").write_text(json.dumps({"build": build, "launch": launch}))


def case_id(index):
    return f"case-{index:04d}"


def plan(rows, staged, output, lang, slot):
    commands = json.loads((staged / "commands.json").read_bytes())
    cases = []
    for index, (request, _) in enumerate(rows):
        name = case_id(index)
        filename = name + ".json"
        (output / filename).write_bytes(request)
        cases.append({"id": name, "request": filename})
    # The JVM bridge specializes a bounded type inside its observation.
    compiles_type = lang in {"kotlin", "scala"} and slot in {"p03-ranged-int", "p06-strings-bytes"}
    compiles_type |= lang == "zig" and slot == "p06-strings-bytes"
    manifest = {
        "build": {"argv": commands["build"], "timeout_seconds": 240},
        "launch": {"argv": commands["launch"]},
        "cases": cases,
        "max_request_bytes": comparator.LIMIT,
        "max_response_bytes": 512 * 1024,
        "case_timeout_seconds": 60 if compiles_type else 15,
    }
    (output / "plan.json").write_text(json.dumps(manifest, separators=(",", ":")))


def passed_status(result):
    return ((result / "exit").read_bytes() == b"0\n" and
            (result / "truncated").read_bytes() == b"false\n")


def judge(rows, results, diagnose=False):
    def refused(name, reason, expected, actual):
        if diagnose:
            comparator.report_failure(name, reason, expected, actual)
        return False

    name, expected = "build", {"exit": "0", "truncated": False}
    try:
        if not passed_status(results / name):
            return refused(name, "build failed", expected, result_status(results / name))
        for index, (_, expected) in enumerate(rows):
            name = case_id(index)
            result = results / name
            if not passed_status(result):
                return refused(name, "execution failed", expected, result_status(result))
            with (result / "stdout").open("rb") as stream:
                raw = stream.read(512 * 1024 + 1)
            actual = comparator.response(raw, 512 * 1024)
            if not comparator.same(actual, expected):
                return refused(name, "mismatch", expected, actual)
    except comparator.CandidateFailure as exc:
        return refused(name, str(exc), expected, exc.actual)
    except FileNotFoundError:
        return refused(name, "missing result", expected, None)
    return True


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
    rows = comparator.cases(slot, staged / "ledger.jsonl")
    if phase == "plan":
        plan(rows, staged, directory("PLAN"), os.environ["SPRINT_BENCH_TAG_lang"], slot)
        return 0
    if phase != "judge":
        raise ValueError("unknown referee phase")
    if not judge(rows, directory("RESULTS"), diagnose=sys.argv[1:] == ["--diagnose"]):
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
