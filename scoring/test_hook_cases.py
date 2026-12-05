"""The one ordered case list: ledger cases, then the scorer's own hook cases (tools/hook_cases.py).

A stand-in family module is put in sys.modules; the stage, plan and judge phases run in this
process through trial-driver.py's own main(), so all three layers read the same list. No real
time, sockets or network.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tools"))
import compare_cases  # noqa: E402
import hook_cases  # noqa: E402
import panel  # noqa: E402
import run_card  # noqa: E402
import toolchains  # noqa: E402
from case_ledger import ledger_path  # noqa: E402

LANG, SLOT = "python2", "p03-ranged-int"
HOOK_ROWS = [
    {"request": {"v": 1, "slot": SLOT, "op": "registered-slot", "params": {"declaration": "a"}, "input": {}},
     "expected": {"ok": True, "value": {"registered": True, "returned_success": True}}},
    {"request": {"v": 1, "slot": SLOT, "op": "registered-slot", "params": {"declaration": "b"}, "input": {}},
     "expected": {"ok": True, "value": {"registered": True, "returned_success": True}}},
]


@contextlib.contextmanager
def family(rows=HOOK_ROWS, lang=LANG, slot=SLOT):
    """A stand-in for the first family module, applying to one (language, slot)."""
    module = types.ModuleType(hook_cases.FAMILIES[0])
    module.applies = lambda l, s: (l, s) == (lang, slot)
    module.hook_rows = lambda l, s: [json.loads(json.dumps(r)) for r in rows]
    saved = {name: sys.modules.get(name) for name in hook_cases.FAMILIES}
    for name in hook_cases.FAMILIES:  # only the stand-in applies, whatever the tree holds
        sys.modules[name] = types.ModuleType(name)
        sys.modules[name].applies = lambda l, s: False
    sys.modules[module.__name__] = module
    try:
        yield
    finally:
        for name, old in saved.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


def ledger():
    return ledger_path(HERE, LANG, SLOT)


class CaseListTest(unittest.TestCase):
    def test_hooks_are_scheduled_from_an_unmodified_ledger(self):
        before = hashlib.sha256(ledger().read_bytes()).hexdigest()
        with family():
            cases = hook_cases.case_list(LANG, SLOT, ledger())
        rows = compare_cases.cases(SLOT, ledger())
        self.assertEqual([c.id for c in cases],
                         [f"case-{i:04d}" for i in range(len(rows))] + ["case-hook-0", "case-hook-1"])
        self.assertEqual([c.source for c in cases], ["ledger"] * len(rows) + ["hook", "hook"])
        self.assertEqual([(c.payload, c.expected) for c in cases[:len(rows)]], rows)
        self.assertEqual(cases[-1].payload, json.dumps(HOOK_ROWS[1]["request"], separators=(",", ":")).encode() + b"\n")
        self.assertEqual(hashlib.sha256(ledger().read_bytes()).hexdigest(), before)

    def test_no_family_no_hook_cases(self):
        with family(lang="zig"):
            cases = hook_cases.case_list(LANG, SLOT, ledger())
        self.assertFalse([c for c in cases if c.source == "hook"])

    def test_same_op_rows_are_kept_and_never_deduplicated(self):
        # two hook rows with the same op that test different declarations both stay
        with family():
            hooks = [c for c in hook_cases.case_list(LANG, SLOT, ledger()) if c.source == "hook"]
        self.assertEqual(len(hooks), 2)
        self.assertNotEqual(hooks[0].payload, hooks[1].payload)

    def test_a_ledger_row_naming_a_hook_id_is_refused_never_dropped_or_doubled(self):
        with tempfile.TemporaryDirectory() as td:
            copy = Path(td) / "ledger.jsonl"
            text = ledger().read_text()
            row = json.loads(text.splitlines()[0])
            row["id"] = "case-hook-0"
            copy.write_text(text + json.dumps(row) + "\n")
            with family(), self.assertRaises(compare_cases.InfrastructureError):
                hook_cases.case_list(LANG, SLOT, copy)

    def test_the_digest_binds_ids_sources_payloads_and_expectations(self):
        with family():
            cases = hook_cases.case_list(LANG, SLOT, ledger())
        digest = hook_cases.case_list_sha256(cases)
        self.assertRegex(digest, r"^[0-9a-f]{64}$")
        changed = [cases[0]._replace(id="case-hook-9")] + cases[1:]
        self.assertNotEqual(hook_cases.case_list_sha256(changed), digest)
        changed = cases[:-1] + [cases[-1]._replace(expected={"ok": True, "value": {"registered": False}})]
        self.assertNotEqual(hook_cases.case_list_sha256(changed), digest)
        with family(lang="zig"):
            self.assertNotEqual(hook_cases.case_list_sha256(hook_cases.case_list(LANG, SLOT, ledger())), digest)
        line = (f"case-hook-1\thook\t{hashlib.sha256(cases[-1].payload).hexdigest()}\t"
                '{"ok":true,"value":{"registered":true,"returned_success":true}}\n')
        self.assertTrue(hook_cases.case_list_sha256(cases[-1:]) ==
                        hashlib.sha256(line.encode()).hexdigest())


def load_trial_driver():
    spec = importlib.util.spec_from_file_location("trial_driver_under_test", HERE / "trial-driver.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ThreeLayersTest(unittest.TestCase):
    """score.main with the build and cases stood in, and every trial-driver phase (stage, plan,
    judge) run in this process through trial-driver.py's own main()."""

    def score(self, reply_for=None, judge_family=True):
        import score
        trial = load_trial_driver()
        with family():
            cases = hook_cases.case_list(LANG, SLOT, ledger())
        by_payload = {c.payload: c for c in cases}
        seen = []

        def fake_case(argv, cwd, env, timeout_sec, request=None, protected=()):
            if not request:
                return "0\n", False, b"", b""
            case = by_payload[Path(request).read_bytes()]
            seen.append(case.id)
            reply = json.dumps(case.expected, separators=(",", ":")).encode() + b"\n"
            if reply_for:
                code, reply = reply_for(case.id, reply)
                return f"{code}\n", False, reply, b""
            return "0\n", False, reply, b""

        def fake_run(argv, **kw):
            env = kw.get("env") or {}
            if "trial-driver.py" not in " ".join(map(str, argv)):
                return subprocess.run(argv, **kw)
            out, err = io.StringIO(), io.StringIO()
            saved_env = dict(os.environ)
            os.environ.clear()
            os.environ.update(env)
            code = 0
            ctx = family() if (judge_family or env.get("SPRINT_BENCH_REFEREE_PHASE") != "judge") else family(lang="zig")
            try:
                with ctx, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    try:
                        code = trial.main()
                    except (ValueError, TypeError, KeyError, OSError, compare_cases.InfrastructureError):
                        print("sprint-bench: phase failed", file=sys.stderr)
                        code = 1
            finally:
                os.environ.clear()
                os.environ.update(saved_env)
            return subprocess.CompletedProcess(argv, code, out.getvalue(), err.getvalue())

        saved = (score.run_case, score.subprocess.run, toolchains.hold_reason, sys.argv)
        out = io.StringIO()
        try:
            score.run_case, score.subprocess.run = fake_case, fake_run
            toolchains.hold_reason = lambda lang: ""
            with family(), tempfile.TemporaryDirectory() as candidate:
                sys.argv = ["score.py", LANG, SLOT, candidate]
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    code = score.main()
        finally:
            score.run_case, score.subprocess.run, toolchains.hold_reason, sys.argv = saved
        return code, out.getvalue(), seen, cases

    def test_the_same_list_is_planned_launched_and_judged(self):
        code, text, seen, cases = self.score()
        self.assertEqual((code, run_card.judge_referee(text, code)[0]), (0, "green"), text)
        # a non-contiguous id set: case-0000..N, then case-hook-0..
        self.assertEqual(seen, [c.id for c in cases])
        self.assertEqual(seen[-2:], ["case-hook-0", "case-hook-1"])

    def test_a_completed_false_observation_is_a_mismatch_naming_the_hook_case(self):
        false = json.dumps({"ok": True, "value": {"registered": True, "returned_success": False}}).encode() + b"\n"
        code, text, _, _ = self.score(lambda cid, reply: (0, false) if cid == "case-hook-0" else (0, reply))
        self.assertEqual(code, 1, text)
        self.assertIn("REFEREE_RED=case-hook-0: mismatch\n", text)
        self.assertEqual(run_card.red_kind("case-hook-0: mismatch"), "mismatch")

    def test_a_lost_process_or_an_incomplete_reply_is_a_hold(self):
        for change, cause in (((-9, b""), "signal 9: case-hook-1"), ((0, b""), "missing-output: case-hook-1"),
                              (("timeout", b""), None)):
            code, text, _, _ = self.score(lambda cid, reply: change if cid == "case-hook-1" else (0, reply))
            self.assertNotIn("REFEREE_VERDICT=red", text)
            if cause:
                self.assertEqual(code, 2, text)
                self.assertIn("REFEREE_HOLD=" + cause, text)
                self.assertTrue(run_card.judge_referee(text, code)[1].startswith("referee: " + cause))
            else:
                self.assertEqual(code, 3, text)
                self.assertIn("REFEREE_TIMEOUT=case-hook-1 ran out of time", text)

    def test_a_hook_mismatch_beside_an_unfinished_ledger_case_is_a_hold(self):
        false = json.dumps({"ok": True, "value": {"registered": False, "returned_success": False}}).encode() + b"\n"

        def change(cid, reply):
            return {"case-hook-0": (0, false), "case-0002": (-9, b"")}.get(cid, (0, reply))
        code, text, _, _ = self.score(change)
        self.assertEqual(code, 2, text)
        self.assertIn("REFEREE_HOLD=signal 9: case-0002", text)
        self.assertNotIn("REFEREE_RED", text)

    def test_an_id_outside_the_schedule_is_rejected(self):
        with family():
            ids = run_card.schedule(LANG, SLOT)
        self.assertIn("case-hook-1", ids)
        self.assertEqual(run_card.red_kind("case-hook-1: mismatch", ids), "mismatch")
        for outside in ("case-hook-2", "case-9999", "case-hook-x"):
            self.assertEqual(run_card.red_kind(f"{outside}: mismatch", ids), "unknown", outside)
        sys.path.insert(0, str(HERE.parent / "perfection"))
        import prove
        text = "case-hook-1: exit=0 mismatch: a\ncase-hook-2: exit=0 mismatch: b\n"
        self.assertEqual([c["case"] for c in prove.referee_lines(text, ids)["cases"]], ["case-hook-1"])

    def test_a_judge_with_another_case_list_decides_nothing(self):
        code, text, _, _ = self.score(judge_family=False)
        self.assertEqual(code, 2, text)
        self.assertIn("REFEREE_VERDICT=hold", text)

    def test_ids_survive_into_the_final_json_and_the_receipt_reader(self):
        sys.path.insert(0, str(HERE.parent / "perfection"))
        import prove
        lines = prove.referee_lines("case-hook-0: exit=0 mismatch: expected x got y\ncase-0003: exit=0 ok\n")
        self.assertEqual([c["case"] for c in lines["cases"]], ["case-hook-0"])
        self.assertEqual(run_card.red_kind("case-hook-12: exited 3"), "case-exit")


if __name__ == "__main__":
    unittest.main()
