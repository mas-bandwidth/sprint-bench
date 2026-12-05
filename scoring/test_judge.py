"""Tests for the gate judge and verdict rules. Run: python3 -m unittest discover scoring."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import panel
import run_card
import toolchains

DW = 'go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_F01FixedFormCore(|NegativeControl)$" ./internal/codegen/zig/'
A, B = "TestSlot_Zig_F01FixedFormCore", "TestSlot_Zig_F01FixedFormCoreNegativeControl"


def out(*lines):
    return "".join(line + "\n" for line in lines)


class GateJudgeTest(unittest.TestCase):
    def judge(self, rc, text, **kw):
        return run_card.judge_gate(DW, rc, text, **kw)[0]

    def test_names(self):
        self.assertEqual(run_card.gate_tests(DW), [A, B])

    def test_pass_needs_both_named_results(self):
        self.assertEqual(self.judge(0, out(f"--- PASS: {A} (0.1s)", f"--- PASS: {B} (0.1s)", "PASS")), "pass")

    def test_named_failure_is_red(self):
        self.assertEqual(self.judge(1, out(f"--- FAIL: {A} (0.1s)", f"--- PASS: {B} (0.1s)", "FAIL")), "fail")

    def test_generic_nonzero_exit_is_never_red(self):
        self.assertEqual(self.judge(1, "exit status 1\n"), "hold")
        self.assertEqual(self.judge(2, ""), "hold")

    def test_hold_beats_red(self):
        text = out("Error downloading org.scala-lang:scala3-compiler_3:3.10.1",
                   "retryable HTTP error: https://repo1.maven.org/... (HTTP 429, Retry-After: 59963 milliseconds)",
                   f"--- FAIL: {B} (66.79s)", "FAIL")
        self.assertEqual(run_card.judge_gate(DW, 1, text)[0], "hold")
        self.assertIn("Error downloading", run_card.judge_gate(DW, 1, text)[1])

    def test_exact_names_only(self):
        # a longer name, a subtest and an indented line are not the card's tests
        text = out(f"--- PASS: {A}Extra (0.1s)", f"    --- PASS: {A}/sub (0.1s)", f"--- PASS: {B} (0.1s)", "PASS")
        self.assertEqual(self.judge(0, text), "hold")  # A has no result: incomplete, never a pass
        self.assertEqual(self.judge(1, text), "hold")

    def test_one_terminal_result_per_test(self):
        text = out(f"--- PASS: {A} (0.1s)", f"--- FAIL: {A} (0.1s)", f"--- PASS: {B} (0.1s)")
        self.assertEqual(self.judge(1, text), "hold")

    # --- review finding 3: an incomplete run is a hold, and hold beats red

    def test_killed_after_one_fail_line_is_a_hold(self):
        text = out("=== RUN   " + A, f"--- FAIL: {A} (0.1s)", "=== RUN   " + B, "signal: killed", "FAIL\tpkg\t0.1s", "FAIL")
        self.assertEqual(self.judge(1, text), "hold")
        self.assertEqual(self.judge(-9, out(f"--- FAIL: {A} (0.1s)")), "hold")
        self.assertEqual(self.judge(137, out(f"--- FAIL: {A} (0.1s)")), "hold")

    def test_fail_with_the_second_test_missing_is_a_hold(self):
        self.assertEqual(self.judge(1, out(f"--- FAIL: {A} (0.1s)", "FAIL")), "hold")

    def test_pass_plus_skip_is_a_hold(self):
        for rc in (0, 1):
            self.assertEqual(self.judge(rc, out(f"--- PASS: {A} (0.1s)", f"--- SKIP: {B} (0.0s)", "PASS")), "hold")
        self.assertEqual(self.judge(1, out(f"--- FAIL: {A} (0.1s)", f"--- SKIP: {B} (0.0s)", "FAIL")), "hold")

    def test_results_that_contradict_the_exit_status_hold(self):
        both = out(f"--- PASS: {A} (0.1s)", f"--- PASS: {B} (0.1s)")
        self.assertEqual(self.judge(1, both), "hold")
        self.assertEqual(self.judge(0, out(f"--- FAIL: {A} (0.1s)", f"--- PASS: {B} (0.1s)")), "hold")

    def test_build_error_is_told_apart_from_a_test_failure(self):
        build = out("./slot_f01-fixed-form-core.go:12:2: undefined: x",
                    "FAIL\tgithub.com/mas-bandwidth/schema/v3/internal/codegen/zig [build failed]", "FAIL")
        verdict, cause = run_card.judge_gate(DW, 1, build)
        self.assertEqual(verdict, "fail")
        self.assertTrue(cause.startswith("gate build error:"), cause)
        verdict, cause = run_card.judge_gate(DW, 1, out(f"--- FAIL: {A} (0.1s)", f"--- PASS: {B} (0.1s)", "FAIL"))
        self.assertEqual(verdict, "fail")
        self.assertTrue(cause.startswith("gate test failure:"), cause)
        # the words alone, in a test's own output, are not a build error
        said = out("    x_test.go:1: saw [build failed] in a log", f"--- FAIL: {A} (0.1s)")
        self.assertEqual(self.judge(1, said), "hold")

    def test_timeout_is_its_own_category(self):
        self.assertEqual(self.judge(None, "", timed_out=True), "timeout")

    def test_combine(self):
        self.assertEqual(run_card.combine("pass", "green"), "pass")
        self.assertEqual(run_card.combine("pass", "red"), "fail")
        self.assertEqual(run_card.combine("fail", "green"), "fail")
        self.assertEqual(run_card.combine("hold", "red"), "hold")      # hold beats red
        self.assertEqual(run_card.combine("fail", "hold"), "hold")
        self.assertEqual(run_card.combine("timeout", "green"), "timeout")
        self.assertEqual(run_card.combine("pass", "not-run"), "hold")

    def test_combine_every_pair(self):
        """Fail needs both components complete: a hold on either side beats everything, a
        timeout on either side beats a red on the other, and a timeout never becomes a fail."""
        want = {  # (gate, referee) -> verdict
            ("pass", "green"): "pass", ("pass", "red"): "fail", ("pass", "hold"): "hold", ("pass", "timeout"): "timeout",
            ("fail", "green"): "fail", ("fail", "red"): "fail", ("fail", "hold"): "hold", ("fail", "timeout"): "timeout",
            ("hold", "green"): "hold", ("hold", "red"): "hold", ("hold", "hold"): "hold", ("hold", "timeout"): "hold",
            ("timeout", "green"): "timeout", ("timeout", "red"): "timeout", ("timeout", "hold"): "hold",
            ("timeout", "timeout"): "timeout",
            ("pass", "not-run"): "hold", ("fail", "not-run"): "hold", ("timeout", "not-run"): "hold",
        }
        for (gate, referee), verdict in want.items():
            self.assertEqual(run_card.combine(gate, referee), verdict, (gate, referee))


class BothWitnessesTest(unittest.TestCase):
    """The final JSON keeps the gate's outcome and cause and the referee's outcome, case and
    cause, whatever the verdict; a gate fail beside a referee timeout is a timeout."""

    GATE = {"pass": (0, out(f"--- PASS: {A} (0.1s)", f"--- PASS: {B} (0.1s)", "PASS")),
            "fail": (1, out(f"--- FAIL: {A} (0.1s)", f"--- PASS: {B} (0.1s)", "FAIL"))}
    REFEREE = {"green": ("REFEREE_VERDICT=green\n", 0),
               "red": ("REFEREE_VERDICT=red\nREFEREE_RED=case-0003: mismatch\n", 1),
               "timeout": ("REFEREE_VERDICT=timeout\nREFEREE_TIMEOUT=case-0006 ran out of time\n", 3),
               "hold": ("REFEREE_VERDICT=hold\nREFEREE_HOLD=signal 9: case-0002 did not finish on its own\n", 2)}

    def run_pair(self, gate, referee, referee_killed_by_limit=False):
        real_run, real_gate, real_hold = run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason
        rc, text = self.GATE[gate]
        try:
            toolchains.hold_reason = lambda lang: ""
            run_card.candidate_wall.run = lambda argv, *a, **kw: run_card.subprocess.CompletedProcess(argv, rc, text.encode(), b"")

            def fake(argv, **kw):
                if referee_killed_by_limit:
                    raise run_card.subprocess.TimeoutExpired(argv, 1)
                stdout, code = self.REFEREE[referee]
                return run_card.subprocess.CompletedProcess(argv, code, stdout, "")
            run_card.subprocess.run = fake
            with tempfile.TemporaryDirectory() as td:
                return run_card.score_candidate({"language": "zig", "slot": "f01-fixed-form-core", "done_when": DW}, Path(td))
        finally:
            run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason = real_run, real_gate, real_hold

    def test_gate_fail_beside_referee_timeout_is_a_timeout_with_both_witnesses(self):
        got = self.run_pair("fail", "timeout")
        self.assertEqual((got["verdict"], got["gate"], got["referee"]), ("timeout", "fail", "timeout"))
        self.assertIn(A, got["gate_cause"])
        self.assertEqual(got["referee_case"], "case-0006 ran out of time")
        self.assertEqual(got["referee_cause"], "referee timeout: case-0006 ran out of time")
        self.assertEqual(got["cause"], got["referee_cause"])
        killed = self.run_pair("fail", "timeout", referee_killed_by_limit=True)
        self.assertEqual((killed["verdict"], killed["referee"]), ("timeout", "timeout"))
        self.assertIn(A, killed["gate_cause"])

    def test_joint_failure_keeps_the_referee_case(self):
        got = self.run_pair("fail", "red")
        self.assertEqual((got["verdict"], got["referee_case"]), ("fail", "case-0003: mismatch"))
        self.assertIn(A, got["gate_cause"])
        self.assertEqual(got["cause"], got["gate_cause"])  # the gate decided; the referee's witness is beside it
        self.assertEqual(got["referee_cause"], "referee: case-0003: mismatch")
        self.assertEqual(got["referee_red_kind"], "mismatch")

    def test_every_pair_keeps_its_witnesses(self):
        for gate in self.GATE:
            for referee in self.REFEREE:
                got = self.run_pair(gate, referee)
                self.assertEqual(got["verdict"], run_card.combine(gate, referee), (gate, referee))
                self.assertEqual(bool(got["gate_cause"]), gate != "pass", (gate, referee))
                self.assertEqual(bool(got["referee_cause"]), referee != "green", (gate, referee))
                self.assertEqual(bool(got["cause"]), got["verdict"] != "pass", (gate, referee))
                if referee != "green":
                    self.assertIn("case-000", got["referee_case"], (gate, referee))
                if got["verdict"] == "fail":
                    self.assertTrue({gate, referee} <= {"pass", "fail", "green", "red"}, (gate, referee))

    def test_a_build_error_is_red_named_build_error_and_keeps_the_compiler_lines(self):
        real_run, real_gate, real_hold = run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason
        rc, text = self.GATE["pass"]
        try:
            toolchains.hold_reason = lambda lang: ""
            run_card.candidate_wall.run = lambda argv, *a, **kw: run_card.subprocess.CompletedProcess(argv, rc, text.encode(), b"")
            run_card.subprocess.run = lambda argv, **kw: run_card.subprocess.CompletedProcess(
                argv, 1, "REFEREE_VERDICT=red\nREFEREE_RED=build: build-error (the candidate does not build against the driver)\n",
                "REFEREE_DIAGNOSTIC build exit=1 build-error\nslot.hpp:12:5: error: 'x' was not declared\n")
            with tempfile.TemporaryDirectory() as td:
                got = run_card.score_candidate({"language": "zig", "slot": "f01-fixed-form-core", "done_when": DW}, Path(td))
        finally:
            run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason = real_run, real_gate, real_hold
        self.assertEqual(got["verdict"], "fail")
        self.assertIn("build-error", got["cause"])
        self.assertTrue(got["referee_case"].startswith("build: build-error"))
        self.assertIn("slot.hpp:12:5: error: 'x' was not declared", got["referee_diagnostic"])

    def test_a_gate_pass_beside_a_hold_names_the_hold(self):
        got = self.run_pair("pass", "hold")
        self.assertEqual((got["verdict"], got["referee_case"]), ("hold", "case-0002"))
        self.assertEqual(got["cause"], "referee: signal 9: case-0002 did not finish on its own")


class RefereeReadingTest(unittest.TestCase):
    """Review finding 1: the referee's word counts only with one verdict line and a matching exit."""

    def test_one_line_and_matching_exit(self):
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=green\n", 0)[0], "green")
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=red\ncase-0001: exit=0 mismatch\n", 1)[0], "red")
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=hold\nREFEREE_HOLD=build x\n", 2), ("hold", "referee infrastructure: build x"))
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=timeout\n", 3)[0], "timeout")

    def test_green_then_killed_holds(self):
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=green\n", -9)[0], "hold")
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=green\n", 137)[0], "hold")

    def test_green_with_exit_2_holds(self):
        for rc in (1, 2, 3):
            self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=green\n", rc)[0], "hold")

    def test_conflicting_or_repeated_lines_hold(self):
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=green\nREFEREE_VERDICT=hold\n", 0)[0], "hold")
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=green\nREFEREE_VERDICT=green\n", 0)[0], "hold")
        self.assertEqual(run_card.judge_referee("", 0)[0], "hold")
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=greenish\n", 0)[0], "hold")
        self.assertEqual(run_card.judge_referee("REFEREE_VERDICT=red\n", 0)[0], "hold")

    def test_score_candidate_never_passes_on_an_unfinished_referee(self):
        """End to end through score_candidate, with the two subprocesses stood in."""
        gate_out = out(f"--- PASS: {A} (0.1s)", f"--- PASS: {B} (0.1s)", "PASS")
        cases = [("REFEREE_VERDICT=green\n", -9), ("REFEREE_VERDICT=green\nREFEREE_VERDICT=hold\n", 0),
                 ("REFEREE_VERDICT=green\n", 2), ("REFEREE_VERDICT=green\n", 0)]
        want = ["hold", "hold", "hold", "pass"]
        got = []
        real_run, real_gate, real_hold = run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason
        try:
            toolchains.hold_reason = lambda lang: ""
            run_card.candidate_wall.run = lambda argv, *a, **kw: run_card.subprocess.CompletedProcess(
                argv, 0, gate_out.encode(), b"")
            with tempfile.TemporaryDirectory() as td:
                for stdout, rc in cases:
                    def fake(argv, **kw):
                        return run_card.subprocess.CompletedProcess(argv, rc, stdout, "")
                    run_card.subprocess.run = fake
                    got.append(run_card.score_candidate({"language": "zig", "slot": "f01-fixed-form-core",
                                                         "done_when": DW}, Path(td))["verdict"])
        finally:
            run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason = real_run, real_gate, real_hold
        self.assertEqual(got, want)


class JudgeProcessTest(unittest.TestCase):
    """Review finding 5: with every expected reply supplied and clean case exits, a judge that
    was killed, is missing, or returns no nonce line decides nothing: hold, never red."""

    LANG, SLOT = "python2", "p03-ranged-int"

    def score(self, judge, reply_for=None, launch=None):
        return self._score(judge, reply_for, launch)

    def _score(self, judge, reply_for=None, launch=None):
        """Run score.main with the build and every case stood in by the ledger's own expected
        reply, and the judge process replaced by `judge` (None runs the real judge).
        `reply_for(index, reply)` may return another (exit, stdout) for a case."""
        import contextlib
        import io
        import json
        import tempfile
        import score
        sys.path.insert(0, str(Path(score.__file__).parent / "tools"))
        import hook_cases
        from case_ledger import ledger_path
        rows = [(c.payload, c.expected) for c in
                hook_cases.case_list(self.LANG, self.SLOT, ledger_path(panel.ROOT / "scoring", self.LANG, self.SLOT))]
        expected = {payload: want for payload, want in rows}
        self.assertGreaterEqual(len(expected), 6)

        def fake_case(argv, cwd, env, timeout_sec, request=None, protected=()):
            if not request:  # the build
                return "0\n", False, b"", b""
            reply = json.dumps(expected[Path(request).read_bytes()], separators=(",", ":")).encode() + b"\n"
            if launch is not None:
                launch.append(argv)
            if reply_for is not None:
                index = int(Path(request).name.removeprefix("request-").removesuffix(".json"))
                code, reply, *err = reply_for(index, reply)
                return f"{code}\n", False, reply, (err[0] if err else b"")
            return "0\n", False, reply, b""

        real_run = score.subprocess.run

        def fake_run(argv, **kw):
            if judge is not None and (kw.get("env") or {}).get("SPRINT_BENCH_REFEREE_PHASE") == "judge":
                return judge(argv)
            return real_run(argv, **kw)

        saved = (score.run_case, score.subprocess.run, toolchains.hold_reason, sys.argv)
        out = io.StringIO()
        try:
            score.run_case, score.subprocess.run = fake_case, fake_run
            toolchains.hold_reason = lambda lang: ""
            with tempfile.TemporaryDirectory() as candidate:
                sys.argv = ["score.py", self.LANG, self.SLOT, candidate]
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    code = score.main()
        finally:
            score.run_case, score.subprocess.run, toolchains.hold_reason, sys.argv = saved
        return code, out.getvalue()

    def done(self, rc, stdout="", stderr=""):
        return lambda argv: run_card.subprocess.CompletedProcess(argv, rc, stdout, stderr)

    def assert_hold(self, code, text):
        self.assertEqual(code, 2, text)
        self.assertIn("REFEREE_VERDICT=hold", text)
        self.assertNotIn("REFEREE_VERDICT=red", text)
        self.assertEqual(run_card.judge_referee(text, code)[0], "hold")

    def test_the_stand_in_replies_are_right_so_the_real_judge_says_green(self):
        code, text = self.score(None)
        self.assertEqual((code, run_card.judge_referee(text, code)[0]), (0, "green"), text)

    def test_judge_killed_by_a_signal_holds(self):
        for rc in (-9, -15, 137):
            self.assert_hold(*self.score(self.done(rc)))

    def test_missing_judge_holds(self):
        def gone(argv):
            raise FileNotFoundError(argv[0])
        self.assert_hold(*self.score(gone))
        self.assert_hold(*self.score(self.done(127, "", "python3: can't open file 'trial-driver.py'")))
        self.assert_hold(*self.score(self.done(2, "", "No such file or directory")))

    def test_missing_or_wrong_nonce_holds(self):
        self.assert_hold(*self.score(self.done(0, "")))
        self.assert_hold(*self.score(self.done(0, "SPRINT-CARDS-REFEREE-PASS 0123456789abcdef0123456789abcdef\n")))

    def test_judge_that_failed_inside_holds(self):
        self.assert_hold(*self.score(self.done(1, "", "sprint-bench: phase failed\n")))

    def test_a_clean_red_with_nothing_witnessed_holds(self):
        # the judge exits 1 cleanly, yet every reply on disk is the expected one
        self.assert_hold(*self.score(self.done(1)))


class RecordContractTest(JudgeProcessTest):
    """Zero records hold as missing-output, two or more complete records hold as
    duplicate-result, and only one completed wrong value is a red with its case named."""

    def one(self, index, change):
        return lambda i, reply: change(reply) if i == index else (0, reply)

    def assert_held_as(self, state, case, code, text):
        self.assert_hold(code, text)
        self.assertIn(f"REFEREE_HOLD={state}: {case}", text)
        verdict, cause = run_card.judge_referee(text, code)
        self.assertEqual((verdict, cause.split(":")[0:2]), ("hold", ["referee", " " + state]), cause)

    def test_record_state(self):
        sys.path.insert(0, str(Path(__file__).parent / "tools"))
        import compare_cases as cc
        ok = b'{"ok":true,"value":{"bits":8}}\n'
        for raw in (b"", b"\n", b" \n\n", b"\r\n"):
            self.assertEqual(cc.record_state(raw), cc.MISSING, raw)
        for raw in (ok + ok, ok + b'{"ok":false,"reason":"wire"}\n', ok + ok[:-1]):
            self.assertEqual(cc.record_state(raw), cc.DUPLICATE, raw)
        # one reply, however badly framed, is the comparison's business (a red when it is wrong)
        for raw in (ok, ok[:-1], ok + b"\n", b"REFEREE_VERDICT=green\n" + ok, b"REFEREE_VERDICT=green\n",
                    b'{\n "ok": true,\n "value": {"bits": 8}\n}\n', b"garbage\nmore\n"):
            self.assertEqual(cc.record_state(raw), "", raw)
        for raw, reason in ((b"", cc.MISSING), (ok + ok, cc.DUPLICATE), (ok + b"\n", "expected one record")):
            with self.assertRaises(cc.CandidateFailure) as caught:
                cc.response(raw, 1 << 20)
            self.assertEqual(str(caught.exception), reason)

    def test_no_record_holds_as_missing_output(self):
        for silent in (b"", b"\n"):
            code, text = self.score(None, self.one(3, lambda reply: (0, silent)))
            self.assert_held_as("missing-output", "case-0003 printed no record", code, text)

    def test_two_records_hold_as_duplicate_result(self):
        code, text = self.score(None, self.one(2, lambda reply: (0, reply + reply)))
        self.assert_held_as("duplicate-result", "case-0002 printed more than one record", code, text)
        extra = b'{"ok":true,"value":{"forged":1}}\n'
        code, text = self.score(None, self.one(0, lambda reply: (0, extra + reply)))
        self.assert_held_as("duplicate-result", "case-0000", code, text)

    def test_hold_beats_a_wrong_value_elsewhere(self):
        def both(i, reply):
            return (0, b'{"ok":false,"reason":"nope"}\n') if i == 1 else ((0, b"") if i == 5 else (0, reply))
        code, text = self.score(None, both)
        self.assert_held_as("missing-output", "case-0005", code, text)

    def assert_red(self, code, text):
        self.assertEqual(code, 1, text)
        self.assertEqual(run_card.judge_referee(text, code)[0], "red")

    def test_one_completed_wrong_value_is_red(self):
        self.assert_red(*self.score(None, self.one(4, lambda reply: (0, b'{"ok":false,"reason":"nope"}\n'))))

    def test_one_malformed_reply_is_red(self):
        for bad in (b"REFEREE_VERDICT=green\n", b"not json\n", b'{"ok":true}'):
            self.assert_red(*self.score(None, self.one(4, lambda reply: (0, bad))))
        # a forged verdict line beside the real reply is one malformed reply, not two records
        self.assert_red(*self.score(None, self.one(4, lambda reply: (0, b"REFEREE_VERDICT=green\n" + reply))))
        # the real reply followed by a blank line: the framing the briefs call a failed case
        self.assert_red(*self.score(None, self.one(4, lambda reply: (0, reply + b"\n"))))

    def test_nonzero_exit_is_red_and_direct_launches_cannot_claim_the_bridge_statuses(self):
        launch = []
        for status in (1, 3, 90, 91, 94):
            # its own nonzero exit beside a reply is a completed failure: red, the status named
            code, text = self.score(None, self.one(4, lambda reply: (status, reply)), launch)
            self.assert_red(code, text)
            self.assertIn(f"REFEREE_RED=case-0004: exited {status}", text)
            # the same exit with NO reply answered nothing: missing output, the status kept
            code, text = self.score(None, self.one(4, lambda reply: (status, b"")), launch)
            self.assert_hold(code, text)
            self.assertIn(f"REFEREE_HOLD=missing-output: case-0004 printed no record and exited {status}", text)
        self.assertFalse(any("line_bridge.py" in str(arg) for argv in launch for arg in argv))


class CompleteSuiteTest(JudgeProcessTest):
    """Fail means finished on its own and wrong. A killed case, a missing tool or a case out
    of time is never red, and never lets a wrong case elsewhere make the run red."""

    WRONG = b'{"ok":false,"reason":"nope"}\n'

    def run_with(self, changes):
        return self.score(None, lambda i, reply: changes.get(i, (0, reply)))

    def test_a_killed_case_holds_with_its_signal(self):
        for status, signal in ((-9, 9), (137, 9), (-15, 15), (139, 11)):
            code, text = self.run_with({2: (status, b"")})
            self.assert_hold(code, text)
            self.assertIn(f"REFEREE_HOLD=signal {signal}: case-0002", text)
            self.assertEqual(run_card.judge_referee(text, code), ("hold", f"referee: signal {signal}: case-0002 did not finish on its own"))

    def test_a_missing_tool_holds(self):
        for status in (125, 126, 127):
            code, text = self.run_with({2: (status, b"")})
            self.assert_hold(code, text)
            self.assertIn(f"REFEREE_HOLD=missing-tool (exit {status}): case-0002", text)

    def test_a_wrong_case_beside_an_unfinished_one_is_never_red(self):
        # both orders: the wrong case first, and the unfinished case first
        for wrong, other in ((1, 6), (6, 1)):
            for status, want in ((-9, 2), (127, 2), ("timeout", 3)):
                code, text = self.run_with({wrong: (0, self.WRONG), other: (status, b"")})
                self.assertEqual(code, want, text)
                self.assertNotIn("REFEREE_VERDICT=red", text)
                self.assertNotIn("REFEREE_RED", text)
                self.assertEqual(run_card.judge_referee(text, code)[0], "hold" if want == 2 else "timeout")

    def test_a_timeout_alone_is_a_timeout(self):
        code, text = self.run_with({4: ("timeout", b"")})
        self.assertEqual((code, run_card.judge_referee(text, code)[0]), (3, "timeout"), text)

    def test_hold_beats_timeout(self):
        code, text = self.run_with({1: ("timeout", b""), 4: (-9, b"")})
        self.assert_hold(code, text)

    def test_a_complete_suite_with_a_wrong_case_is_red_and_names_the_case(self):
        code, text = self.run_with({4: (0, self.WRONG), 7: (0, self.WRONG)})
        self.assertEqual(code, 1, text)
        self.assertIn("REFEREE_VERDICT=red\nREFEREE_RED=case-0004: mismatch\n", text)
        self.assertNotIn("nope", text)  # the id and the kind of failure, never a value
        code, text = self.run_with({5: (2, self.WRONG)})
        self.assertIn("REFEREE_RED=case-0005: exited 2", text)
        self.assertEqual(code, 1)

    def test_a_nonzero_exit_with_no_reply_holds_and_keeps_the_status_and_the_stderr(self):
        import score
        real_write = score.write_result

        def write(res_dir, exit_str, trunc, out_bytes, err):
            if res_dir.name == "case-0003":
                exit_str, out_bytes, err = "1\n", b"", b"Traceback: boom at slot.py line 7\n"
            real_write(res_dir, exit_str, trunc, out_bytes, err)
        score.write_result = write
        import contextlib, io
        try:
            code, text = self.score(None)
        finally:
            score.write_result = real_write
        self.assert_hold(code, text)
        self.assertIn("REFEREE_HOLD=missing-output: case-0003 printed no record and exited 1", text)
        self.assertEqual(run_card.judge_referee(text, code),
                         ("hold", "referee: missing-output: case-0003 printed no record and exited 1"))

    def test_diagnostics_keep_exit_status_and_stderr(self):
        import score
        with tempfile.TemporaryDirectory() as td:
            results = Path(td)
            score.write_result(results / "case-0001", "1\n", False, b"", b"Traceback: boom at slot.py line 7\n")
            score.write_result(results / "case-0002", "0\n", False, b"{}\n", b"")
            shown = score.diagnostics(results, [("case-0001", "hold", "missing-output (exited 1)"), ("case-0002", "ok", "")])
        self.assertIn("REFEREE_DIAGNOSTIC case-0001 exit=1 hold missing-output (exited 1)", shown)
        self.assertIn("boom at slot.py line 7", shown)
        self.assertNotIn("case-0002", shown)

    def test_run_card_keeps_the_case_on_a_normal_red(self):
        gate_out = out(f"--- PASS: {A} (0.1s)", f"--- PASS: {B} (0.1s)", "PASS")
        real_run, real_gate, real_hold = run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason
        try:
            toolchains.hold_reason = lambda lang: ""
            run_card.candidate_wall.run = lambda argv, *a, **kw: run_card.subprocess.CompletedProcess(
                argv, 0, gate_out.encode(), b"")
            run_card.subprocess.run = lambda argv, **kw: run_card.subprocess.CompletedProcess(
                argv, 1, "REFEREE_VERDICT=red\nREFEREE_RED=case-0004: mismatch\n", "")
            with tempfile.TemporaryDirectory() as td:
                got = run_card.score_candidate({"language": "zig", "slot": "f01-fixed-form-core", "done_when": DW}, Path(td))
        finally:
            run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason = real_run, real_gate, real_hold
        self.assertEqual((got["verdict"], got["referee_case"]), ("fail", "case-0004: mismatch"))
        self.assertEqual(got["cause"], "referee: case-0004: mismatch")

    def test_a_killed_build_holds(self):
        import score
        real = score.run_case
        calls = []

        def killed_build(argv, cwd, env, timeout_sec, request=None, protected=()):
            calls.append(request)
            return "-9\n", False, b"", b""
        saved = (score.run_case, toolchains.hold_reason, sys.argv)
        import contextlib, io
        text = io.StringIO()
        try:
            score.run_case, toolchains.hold_reason = killed_build, lambda lang: ""
            with tempfile.TemporaryDirectory() as candidate:
                sys.argv = ["score.py", self.LANG, self.SLOT, candidate]
                with contextlib.redirect_stdout(text), contextlib.redirect_stderr(io.StringIO()):
                    code = score.main()
        finally:
            score.run_case, toolchains.hold_reason, sys.argv = saved
        self.assert_hold(code, text.getvalue())
        self.assertIn("REFEREE_HOLD=build signal 9", text.getvalue())
        self.assertEqual(calls, [None])  # no case was run

    def test_a_missing_runtime_in_a_case_holds(self):
        signature = toolchains.INFRA_SIGNATURES[0]
        real = self.score

        import score
        real_write = score.write_result

        def write(res_dir, exit_str, trunc, out_bytes, err):
            if res_dir.name == "case-0003":
                exit_str, out_bytes, err = "1\n", b"", signature.encode()
            real_write(res_dir, exit_str, trunc, out_bytes, err)
        score.write_result = write
        try:
            code, text = real(None)
        finally:
            score.write_result = real_write
        self.assert_hold(code, text)
        self.assertIn("REFEREE_HOLD=missing-tool: case-0003", text)


class OutputLimitTest(JudgeProcessTest):
    """An imposed limit is never a fail: a case or build whose output passed the scorer's
    limit holds as output-limit, beside a wrong case too, and is never a proof witness."""

    def with_write(self, change):
        import score
        real_write = score.write_result

        def write(res_dir, exit_str, trunc, out_bytes, err):
            exit_str, trunc, out_bytes = change(res_dir.name, exit_str, trunc, out_bytes)
            real_write(res_dir, exit_str, trunc, out_bytes, err)
        score.write_result = write
        try:
            return self.score(None)
        finally:
            score.write_result = real_write

    def test_a_truncated_case_holds(self):
        code, text = self.with_write(lambda name, e, t, o: (e, True, o[:10]) if name == "case-0002" else (e, t, o))
        self.assert_hold(code, text)
        self.assertIn("REFEREE_HOLD=output-limit: case-0002", text)
        self.assertEqual(run_card.judge_referee(text, code)[1].split(":")[:2], ["referee", " output-limit"])

    def test_an_oversized_reply_holds_even_beside_a_wrong_case(self):
        big = b'{"ok":true,"value":"' + b"x" * (600 * 1024) + b'"}\n'
        wrong = b'{"ok":false,"reason":"nope"}\n'
        code, text = self.with_write(lambda name, e, t, o: (e, t, big) if name == "case-0003" else
                                     ((e, t, wrong) if name == "case-0001" else (e, t, o)))
        self.assert_hold(code, text)
        self.assertIn("REFEREE_HOLD=output-limit: case-0003", text)
        self.assertNotIn("REFEREE_RED", text)

    def test_a_truncated_build_holds(self):
        import score
        real = score.run_case

        def truncated_build(argv, cwd, env, timeout_sec, request=None, protected=()):
            return ("0\n", True, b"x", b"") if request is None else real(argv, cwd, env, timeout_sec, request, protected)
        score.run_case = truncated_build
        saved = (toolchains.hold_reason, sys.argv)
        import contextlib, io
        text = io.StringIO()
        try:
            toolchains.hold_reason = lambda lang: ""
            with tempfile.TemporaryDirectory() as candidate:
                sys.argv = ["score.py", self.LANG, self.SLOT, candidate]
                with contextlib.redirect_stdout(text), contextlib.redirect_stderr(io.StringIO()):
                    code = score.main()
        finally:
            score.run_case = real
            toolchains.hold_reason, sys.argv = saved
        text = text.getvalue()
        self.assert_hold(code, text)
        self.assertIn("REFEREE_HOLD=output-limit: the build", text)

    def test_never_a_fail_kind(self):
        self.assertNotIn("output-limit", run_card.FAIL_KINDS)


class MissingRuntimeBesideTimeoutTest(JudgeProcessTest):
    """A runtime that is not installed holds the run even when another case ran out of time,
    in either order: missing-tool outranks timeout."""

    def run_with(self, missing, late):
        import score
        signature = toolchains.INFRA_SIGNATURES[0]
        real_write = score.write_result

        def write(res_dir, exit_str, trunc, out_bytes, err):
            if res_dir.name == f"case-{missing:04d}":
                exit_str, out_bytes, err = "1\n", b"", signature.encode()
            if res_dir.name == f"case-{late:04d}":
                exit_str, trunc, out_bytes = "timeout\n", True, b""
            real_write(res_dir, exit_str, trunc, out_bytes, err)
        score.write_result = write
        try:
            return self.score(None)
        finally:
            score.write_result = real_write

    def test_both_orders_hold_as_missing_tool(self):
        for missing, late in ((2, 6), (6, 2)):
            code, text = self.run_with(missing, late)
            self.assert_hold(code, text)
            self.assertIn(f"REFEREE_HOLD=missing-tool: case-{missing:04d}", text)
            self.assertNotIn("REFEREE_VERDICT=timeout", text)

    def test_a_timeout_with_no_missing_tool_is_still_a_timeout(self):
        code, text = self.run_with(99, 4)
        self.assertEqual((code, run_card.judge_referee(text, code)[0]), (3, "timeout"), text)


class BridgedRecordContractTest(RecordContractTest):
    """The same contract where the trusted line bridge sits between the scorer and the driver."""

    LANG, SLOT = "python2", "p02-int-bits"

    def score(self, judge, reply_for=None, launch=None):
        import json
        sys.path.insert(0, str(Path(__file__).parent / "tools"))
        import compare_cases
        rows = compare_cases.cases(self.SLOT, panel.ROOT / "scoring" / "cases" / (self.SLOT + ".jsonl"))
        self.rows = len(rows)
        return self._score(judge, reply_for, launch)

    def test_no_record_holds_as_missing_output(self):
        code, text = self.score(None, self.one(3, lambda reply: (90, b"")))
        self.assert_held_as("missing-output", "case-0003 printed no record", code, text)

    def test_two_records_hold_as_duplicate_result(self):
        code, text = self.score(None, self.one(2, lambda reply: (91, b"")))
        self.assert_held_as("duplicate-result", "case-0002 printed more than one record", code, text)

    def test_hold_beats_a_wrong_value_elsewhere(self):
        def both(i, reply):
            return (0, b'{"ok":false,"reason":"nope"}\n') if i == 1 else ((90, b"") if i == 5 else (0, reply))
        code, text = self.score(None, both)
        self.assert_held_as("missing-output", "case-0005", code, text)

    def test_nonzero_exit_is_red_and_direct_launches_cannot_claim_the_bridge_statuses(self):
        launch = []
        # the driver's own exit beside a reply: red, with the true status the bridge named
        for status in (1, 3, 7, 90):
            line = f"\nline_bridge: driver exited {status} after a reply\n".encode()
            code, text = self.score(None, self.one(4, lambda reply: (95, b"", line)), launch)
            self.assert_red(code, text)
            self.assertIn(f"REFEREE_RED=case-0004: exited {status}\n", text)
            self.assertEqual(run_card.red_kind(f"case-0004: exited {status}"), "case-exit")
        code, text = self.score(None, self.one(4, lambda reply: (94, b"")), launch)
        self.assert_hold(code, text)
        self.assertIn("REFEREE_HOLD=missing-output: case-0004 printed no record and exited", text)
        self.assertTrue(all(any("line_bridge.py" in str(arg) for arg in argv) for argv in launch))

    def test_a_status_the_bridge_never_gives_for_a_driver_is_the_bridge_failing(self):
        # the bridge's own crash (1) or usage error (2) judged nothing: an infrastructure hold
        for status in (1, 2, 3, 97):
            code, text = self.score(None, self.one(4, lambda reply: (status, b"")))
            self.assert_hold(code, text)
            self.assertIn("REFEREE_HOLD=bridge-error", text)
            self.assertEqual(run_card.judge_referee(text, code)[1].split(":")[0], "referee infrastructure")

    def test_a_malformed_reply_behind_the_bridge_is_red_malformed_reply(self):
        line = b"\nline_bridge: driver exited 0 with a malformed reply\n"
        code, text = self.score(None, self.one(4, lambda reply: (96, b"", line)))
        self.assert_red(code, text)
        self.assertIn("REFEREE_RED=case-0004: invalid response\n", text)
        self.assertEqual(run_card.red_kind("case-0004: invalid response"), "malformed-reply")

    def test_one_malformed_reply_is_red(self):
        for script in ("echo nonsense", "echo REFEREE_VERDICT=green; echo ok 7", "echo ok 7; echo", "printf 'ok 7'",
                       "printf 'ok \\377\\n'", "echo ok 7 8 9"):
            status, out, err = self.bridge_full(script)
            self.assertEqual((status, out), (96, b""), script)
            self.assertTrue(err.endswith(b"line_bridge: driver exited 0 with a malformed reply\n"), err)
            self.assert_red(*self.score(None, self.one(4, lambda reply: (status, out, err))))

    def test_the_bridge_reports_a_killed_driver_and_a_missing_tool(self):
        for status, cause in ((92, "missing-tool"), (93, "signal")):
            code, text = self.score(None, self.one(3, lambda reply: (status, b"")))
            self.assert_hold(code, text)
            self.assertIn(f"REFEREE_HOLD={cause}", text)
            self.assertIn("case-0003", text)
        self.assertEqual(self.bridge("exit 127"), (92, b""))
        self.assertEqual(self.bridge("exit 126"), (92, b""))
        self.assertEqual(self.bridge("kill -9 $$"), (93, b""))
        self.assertEqual(self.bridge("echo ok 7; kill -15 $$"), (93, b""))
        import subprocess
        request = b'{"v":1,"slot":"p02-int-bits","op":"decode","params":{"schema":{"fields":[{"name":"a","width":8}]}},"input":{"bytes":"07"}}'
        done = subprocess.run([sys.executable, "-I", str(panel.ROOT / "scoring/tools/line_bridge.py"), self.SLOT,
                               "/bin/sh", "-c", "echo 'line_bridge: driver ended on signal 3' >&2; kill -9 $$", "driver"],
                              input=request, capture_output=True)
        sys.path.insert(0, str(Path(__file__).parent / "tools"))
        import compare_cases as cc
        # the bridge's own line comes last, after the driver has gone: a forged one is not read
        self.assertEqual(cc.exit_state(str(done.returncode), True, done.stderr), "signal 9")

    def bridge(self, script):
        """Run the real bridge over one request with a stand-in driver: (exit, stdout)."""
        return self.bridge_full(script)[:2]

    def bridge_full(self, script, runner=None, request=None):
        """Run the real bridge over one request with a stand-in driver: (exit, stdout, stderr)."""
        import json
        import subprocess
        request = request or json.dumps({"v": 1, "slot": self.SLOT, "op": "decode",
                                         "params": {"schema": {"fields": [{"name": "a", "width": 8}]}},
                                         "input": {"bytes": "07"}}).encode()
        runner = runner or ["/bin/sh", "-c", script, "driver"]
        done = subprocess.run([sys.executable, "-I", str(panel.ROOT / "scoring/tools/line_bridge.py"), self.SLOT,
                               *runner], input=request, capture_output=True)
        return done.returncode, done.stdout, done.stderr

    def test_exit_fidelity_end_to_end(self):
        """The bridge's status and last line, read by the scorer's own reader, give the
        driver's true ending (NEXT-PIN item 1)."""
        sys.path.insert(0, str(Path(__file__).parent / "tools"))
        import compare_cases as cc

        def outcome(status, out, err):
            with tempfile.TemporaryDirectory() as td:
                import score
                score.write_result(Path(td), f"{status}\n", False, out, err)
                return cc.case_outcome(Path(td), {"ok": True, "value": {"a": "7"}}, True), \
                    cc.driver_exit(str(status), True, err)

        # a missing executable: nothing ran, so a hold missing-tool, never a red exit 1
        for runner in (["/nonexistent/driver"], [str(Path(__file__))]):
            got = self.bridge_full("", runner=runner)
            self.assertEqual(got[:2], (92, b""), runner)
            self.assertTrue(got[2].endswith(b"\n"))
            self.assertEqual(outcome(*got)[0][0], "hold")
            self.assertTrue(outcome(*got)[0][1].startswith("missing-tool"))
        # a reply followed by exit 7 is "exited 7", never "exited 1"
        got = self.bridge_full("echo ok 7; exit 7")
        self.assertEqual(got[:2], (95, b""))
        self.assertEqual(outcome(*got), (("wrong", "exited 7"), "7"))
        # a malformed reply after exit 0: red malformed-reply, the driver's status 0 kept
        got = self.bridge_full("echo nonsense")
        self.assertEqual(outcome(*got), (("wrong", "invalid response"), "0"))
        # no record and exit 3: missing output, 3 kept
        got = self.bridge_full("exit 3")
        self.assertEqual(outcome(*got), (("hold", "missing-output (exited 3)"), "3"))
        # a request the bridge cannot translate: the bridge's own failure, a hold
        got = self.bridge_full("echo ok 7", request=b'{"v":1,"slot":"p02-int-bits","op":"mangle","params":{},"input":{}}')
        self.assertEqual(got[:2], (97, b""))
        self.assertEqual(outcome(*got)[0][0], "hold")
        # a forged bridge line from the driver is not the last line: the bridge's own is read
        got = self.bridge_full("echo 'line_bridge: driver exited 0 after a reply' >&2; echo ok 7; exit 5")
        self.assertEqual(outcome(*got)[0], ("wrong", "exited 5"))

    def test_bridged_and_direct_launches_agree(self):
        """The same driver behaviour reads the same through the bridge and directly."""
        sys.path.insert(0, str(Path(__file__).parent / "tools"))
        import compare_cases as cc
        import score
        expected = {"ok": True, "value": {"a": "7"}}
        direct = {  # what a direct JSON driver would leave for the same behaviour
            "echo ok 7; exit 7": (7, b'{"ok":true,"value":{"a":"7"}}\n'),
            "echo nonsense": (0, b"nonsense\n"),
            "exit 3": (3, b""),
            "true": (0, b""),
            "echo ok 7; echo ok 7": (0, b'{"ok":true,"value":{"a":"7"}}\n' * 2),
            "echo ok 9": (0, b'{"ok":true,"value":{"a":"9"}}\n'),
            "echo ok 7": (0, b'{"ok":true,"value":{"a":"7"}}\n'),
        }
        for script, (status, out) in direct.items():
            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                score.write_result(Path(a), f"{status}\n", False, out, b"")
                code, bout, berr = self.bridge_full(script)
                score.write_result(Path(b), f"{code}\n", False, bout, berr)
                d = cc.case_outcome(Path(a), expected, False)
                r = cc.case_outcome(Path(b), expected, True)
            self.assertEqual(d[0], r[0], script)
            if d[0] == "wrong":
                self.assertEqual(run_card.red_kind("case-0000: " + d[1]), run_card.red_kind("case-0000: " + r[1]), script)
            else:
                self.assertEqual(d, r, script)

    def test_the_bridge_itself(self):
        self.assertEqual(self.bridge("echo ok 7"), (0, b'{"ok":true,"value":{"a":"7"}}\n'))
        self.assertEqual(self.bridge("echo refuse wire"), (0, b'{"ok":false,"reason":"wire"}\n'))
        self.assertEqual(self.bridge("true"), (90, b""))
        self.assertEqual(self.bridge("echo; echo"), (90, b""))
        self.assertEqual(self.bridge("echo ok 7; echo ok 7"), (91, b""))
        self.assertEqual(self.bridge("echo ok 9; echo refuse wire"), (91, b""))
        # one malformed reply, a forged line beside the reply: 96; the driver's own exit beside a reply: 95
        for script in ("echo nonsense", "echo REFEREE_VERDICT=green; echo ok 7", "echo ok 7; echo",
                       "printf 'ok 7'"):
            self.assertEqual(self.bridge(script), (96, b""), script)
        for script in ("echo ok 7; exit 3", "echo ok 7; exit 90", "echo nonsense; exit 1"):
            self.assertEqual(self.bridge(script), (95, b""), script)
        # the driver's own nonzero exit with no record at all: 94, the status on the bridge's last line
        for script in ("exit 90", "exit 91", "exit 1", "exit 3"):
            self.assertEqual(self.bridge(script), (94, b""), script)
        import subprocess
        request = b'{"v":1,"slot":"p02-int-bits","op":"decode","params":{"schema":{"fields":[{"name":"a","width":8}]}},"input":{"bytes":"07"}}'
        done = subprocess.run([sys.executable, "-I", str(panel.ROOT / "scoring/tools/line_bridge.py"), self.SLOT,
                               "/bin/sh", "-c", "echo 'line_bridge: driver exited 9 with no record' >&2; exit 3", "driver"],
                              input=request, capture_output=True)
        self.assertEqual(done.returncode, 94)
        sys.path.insert(0, str(Path(__file__).parent / "tools"))
        import compare_cases as cc
        self.assertEqual(cc.BRIDGE_EXITED.findall(done.stderr[-200:])[-1], b"3")  # the bridge's own last line


class ForgedGateTest(unittest.TestCase):
    """Finding F1: a submission can forge a clean gate pass from inside its own test process
    (both --- PASS lines, then syscall.Exit(0)). The gate cannot tell; the referee decides, so a
    forged gate never makes a pass on its own."""

    FORGED = out(f"=== RUN   {A}", f"--- PASS: {A} (0.00s)", f"=== RUN   {B}", f"--- PASS: {B} (0.00s)", "PASS")

    def scored(self, referee_rc, referee_stdout):
        real_run, real_gate, real_hold = run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason
        try:
            toolchains.hold_reason = lambda lang: ""
            run_card.candidate_wall.run = lambda argv, *a, **kw: run_card.subprocess.CompletedProcess(
                argv, 0, self.FORGED.encode(), b"")
            run_card.subprocess.run = lambda argv, **kw: run_card.subprocess.CompletedProcess(
                argv, referee_rc, referee_stdout, "")
            with tempfile.TemporaryDirectory() as td:
                return run_card.score_candidate({"language": "zig", "slot": "f01-fixed-form-core", "done_when": DW},
                                                Path(td))
        finally:
            run_card.subprocess.run, run_card.candidate_wall.run, toolchains.hold_reason = real_run, real_gate, real_hold

    def test_the_gate_alone_reads_the_forgery_as_a_pass(self):
        self.assertEqual(run_card.judge_gate(DW, 0, self.FORGED), ("pass", ""))

    def test_the_referee_decides(self):
        got = self.scored(1, "REFEREE_VERDICT=red\nREFEREE_RED=case-0002: mismatch\n")
        self.assertEqual((got["gate"], got["verdict"], got["referee_red_kind"]), ("pass", "fail", "mismatch"))
        got = self.scored(2, "REFEREE_VERDICT=hold\nREFEREE_HOLD=missing-output: case-0000 printed no record\n")
        self.assertEqual((got["gate"], got["verdict"]), ("pass", "hold"))
        got = self.scored(3, "REFEREE_VERDICT=timeout\nREFEREE_TIMEOUT=case-0001 ran out of time\n")
        self.assertEqual((got["gate"], got["verdict"]), ("pass", "timeout"))
        got = self.scored(0, "REFEREE_VERDICT=green\n")
        self.assertEqual(got["verdict"], "pass")


class CountingRuleTest(unittest.TestCase):
    """A fail is code that finished red, its kind named (mismatch, build-error, case-exit,
    malformed-reply); holds and timeouts are never fails; only a witnessed mismatch is a
    card-proof witness; an attempt with no code graded is a hold (harness-reply)."""

    def r(self, verdict, referee="red", kind=None, gate_cause=""):
        return {"verdict": verdict, "referee": referee, "referee_red_kind": kind, "gate_cause": gate_cause}

    def test_fail_kinds_and_witnesses(self):
        for kind in run_card.FAIL_KINDS:
            self.assertEqual(run_card.fail_kind(self.r("fail", kind=kind)), kind)
            self.assertEqual(run_card.proof_witness(self.r("fail", kind=kind)), kind == "mismatch")
        self.assertEqual(run_card.fail_kind(self.r("fail", "green", gate_cause="gate build error: x")), "build-error")
        for verdict in ("hold", "timeout", "pass"):
            self.assertIsNone(run_card.fail_kind(self.r(verdict, kind="mismatch")))
        self.assertEqual(run_card.red_kind("case-0003: invalid response"), "malformed-reply")
        self.assertEqual(run_card.red_kind("case-0003: expected one record"), "malformed-reply")
        self.assertEqual(run_card.red_kind("case-0003: exited 7"), "case-exit")
        self.assertEqual(run_card.red_kind("build: build-error (x)"), "build-error")

    def test_bench_summary(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import bench
        results = [self.r("fail", kind="mismatch"), self.r("fail", kind="malformed-reply"),
                   self.r("fail", kind="case-exit"), self.r("fail", "green", gate_cause="gate build error: y"),
                   {"verdict": "hold", "cause": "harness-reply: the reply is not JSON"},
                   {"verdict": "timeout"}, {"verdict": "pass"}]
        counts, kinds, witnesses = bench.summary_counts(results)
        self.assertEqual(counts, {"pass": 1, "fail": 4, "hold": 1, "timeout": 1})
        self.assertEqual(kinds, {"build-error": 1, "case-exit": 1, "malformed-reply": 1, "mismatch": 1})
        self.assertEqual(witnesses, 1)
        line = bench.summary_line(counts, kinds, witnesses)
        self.assertIn("failed 4", line)
        self.assertIn("1 witnessed mismatch", line)

    def test_a_reply_that_is_not_a_file_map_is_a_hold(self):
        import inspect
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import bench
        source = inspect.getsource(bench.run_one)
        start = source.index("except ReplyError")
        block = source[start:source.index("return outcome", start)]
        self.assertIn('outcome["verdict"] = "hold"', block)
        self.assertIn('"harness-reply: ', block)
        self.assertNotIn('"fail"', block)


class HarnessFailureTest(unittest.TestCase):
    """Review finding 2: a harness that could not run is a hold; BASE is never graded as the model."""

    def run_one(self, command):
        import argparse
        import bench
        card = panel.ROOT / "cards" / "python2" / "ranged-integers.md"
        args = argparse.Namespace(harness_command=command, card_timeout=60, keep_candidates="")
        scored = []
        real = (run_card.schema_export, run_card.score_candidate, toolchains.hold_reason)
        try:
            toolchains.hold_reason = lambda lang: ""
            run_card.schema_export = lambda sha, lang, dest: dest.mkdir(parents=True)

            def fake_score(meta, candidate, **kw):  # what scoring an untouched BASE says
                scored.append(candidate)
                return {"gate_exit": 1, "gate": "fail", "referee": "red", "verdict": "fail",
                        "cause": "gate test failure", "gate_output": "", "referee_output": ""}
            run_card.score_candidate = fake_score
            return bench.run_one(args, card), scored
        finally:
            run_card.schema_export, run_card.score_candidate, toolchains.hold_reason = real

    def test_missing_harness_command_holds_and_scores_nothing(self):
        outcome, scored = self.run_one("/nonexistent/harness-command")
        self.assertEqual(outcome["verdict"], "hold")
        self.assertFalse(outcome["passed"])
        self.assertIn("127", outcome["cause"])
        self.assertEqual(scored, [])
        # the launch failure is recorded on the submission's side; the scorer never ran
        self.assertEqual(outcome["harness_exit"], 127)
        self.assertTrue(outcome["submission"].startswith("none: harness"), outcome["submission"])
        self.assertEqual((outcome["gate"], outcome["referee"]), ("not-run", "not-run"))

    def test_harness_that_exits_nonzero_or_is_killed_holds(self):
        for command in ("exit 1", "kill -9 $$"):
            outcome, scored = self.run_one(command)
            self.assertEqual(outcome["verdict"], "hold", command)
            self.assertEqual(scored, [], command)

    def test_harness_that_exits_zero_is_scored(self):
        outcome, scored = self.run_one("true")
        self.assertEqual(outcome["verdict"], "fail")
        self.assertEqual(len(scored), 1)
        self.assertEqual((outcome["submission"], outcome["harness_exit"]), ("made", 0))
        self.assertEqual((outcome["gate"], outcome["referee"]), ("fail", "red"))


class ToolchainTest(unittest.TestCase):
    def test_lock_is_well_formed(self):
        rows = toolchains.scala_lock()
        self.assertEqual(len(rows), 40)
        for digest, rel in rows:
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            self.assertFalse(rel.startswith(("/", "http")))
        self.assertTrue(any(rel.endswith("scala3-compiler_3-3.10.1.jar") for _, rel in rows))
        self.assertTrue(any(rel.endswith("munit_3-1.2.1.jar") for _, rel in rows))

    def test_empty_cache_is_a_named_problem(self):
        self.assertIn("is not in the Scala cache", toolchains.scala_cache_problem(Path("/nonexistent-cache")))


class PanelTest(unittest.TestCase):
    def test_panel_json_matches_the_tree(self):
        self.assertEqual(panel.verify(), "", "panel.json is stale: python3 scoring/panel.py write <new version>")

    def test_every_card_is_listed_once(self):
        cards = [c["card"] for c in panel.load()["cards"]]
        self.assertEqual(len(cards), len(set(cards)))
        root = panel.ROOT / "cards"
        files = {p.relative_to(root).with_suffix("").as_posix() for p in root.rglob("*.md")}
        self.assertEqual(set(cards), files)

    # --- review finding 4: the stored rows are checked, not only the stored digest

    def tampered(self, change):
        import json
        import tempfile
        stored = panel.load()
        change(stored)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(stored, f)
        self.addCleanup(Path(f.name).unlink)
        return Path(f.name)

    def test_a_changed_stored_base_is_caught_with_the_digest_left_alone(self):
        path = self.tampered(lambda p: p["cards"][0].__setitem__("base", "0" * 40))
        self.assertIn("base", panel.verify(path))
        real = panel.PANEL
        try:
            panel.PANEL = path
            self.assertEqual(panel.main(["check"]), 1)
            with self.assertRaises(ValueError):
                run_card.panel_id()
        finally:
            panel.PANEL = real

    def test_the_digest_is_recomputed_from_the_stored_rows(self):
        def forge(p):  # a row edited and the digest recomputed over the edit: still not this tree
            p["cards"][0]["base"] = "0" * 40
            body = {"version": p["version"], "scoring_sha256": p["scoring_sha256"], "cards": p["cards"]}
            import json
            p["digest"] = panel.sha(json.dumps(body, sort_keys=True, separators=(",", ":")).encode())
        self.assertIn("base", panel.verify(self.tampered(forge)))
        # rows left alone, digest swapped: the stored rows no longer give the stored digest
        self.assertIn("the stored rows give", panel.verify(self.tampered(lambda p: p.__setitem__("digest", "0" * 64))))

    def test_other_edits_to_the_stored_panel_are_caught(self):
        edits = {
            "revision": lambda p: p["cards"][3].__setitem__("revision", 9),
            "brief_sha256": lambda p: p["cards"][5].__setitem__("brief_sha256", "0" * 64),
            "scoring_sha256": lambda p: p.__setitem__("scoring_sha256", "0" * 64),
            "not in panel.json": lambda p: p["cards"].pop(7),
            "does not have": lambda p: p["cards"].append(dict(p["cards"][0], card="zz/extra")),
            "panel": lambda p: p.__setitem__("panel", "sprint-bench-panel-other"),
            "unknown fields": lambda p: p.__setitem__("note", "x"),
        }
        for expect, change in edits.items():
            self.assertIn(expect, panel.verify(self.tampered(change)), expect)

    def test_scoring_refuses_a_stale_panel(self):
        path = self.tampered(lambda p: p["cards"][0].__setitem__("base", "0" * 40))
        real = panel.PANEL
        try:
            panel.PANEL = path
            import contextlib
            import io
            argv, sys.argv = sys.argv, ["run_card.py", "python2/ranged-integers", str(panel.ROOT / "docs")]
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(run_card.main(), 2)
            self.assertIn("panel.json does not match", err.getvalue())
        finally:
            panel.PANEL = real
            sys.argv = argv



class FinalReceiptTest(unittest.TestCase):
    def run_receipt(self, referee_stdout, referee_exit, gate_result="FAIL", referee_stderr=""):
        import contextlib
        import io
        import json
        from unittest.mock import patch

        card = "cpp2/integer-bits"
        meta = run_card.parse_card(panel.ROOT / "cards" / (card + ".md"))
        names = run_card.gate_tests(meta["done_when"])
        gate_output = "\n".join(f"--- {gate_result}: {name} (0.1s)" for name in names)
        gate = run_card.subprocess.CompletedProcess([], int(gate_result == "FAIL"), gate_output.encode(), b"")
        referee = run_card.subprocess.CompletedProcess([], referee_exit, referee_stdout, referee_stderr)
        with tempfile.TemporaryDirectory() as submission, contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(run_card.sys, "argv", ["run.sh", card, submission]))
            stack.enter_context(patch.object(run_card, "panel_id", return_value={"digest": "test"}))
            stack.enter_context(patch.object(run_card, "schema_export", side_effect=lambda sha, lang, dest: dest.mkdir()))
            stack.enter_context(patch.object(run_card, "toolchain_env", return_value={}))
            stack.enter_context(patch.object(toolchains, "hold_reason", return_value=""))
            stack.enter_context(patch.object(run_card.candidate_wall, "run", return_value=gate))
            stack.enter_context(patch.object(run_card.subprocess, "run", return_value=referee))
            capture = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            self.assertEqual(run_card.main(), 1)
        return json.loads(capture.getvalue().splitlines()[-1])

    def test_named_case_build_and_case_exit_survive_a_gate_failure(self):
        for witness, kind in [("case-0000: mismatch", "mismatch"),
                              ("build: the candidate does not build against the driver", "build-error"),
                              ("case-0000: exited 1", "case-exit"),
                              ("build: output limit", "output-limit")]:
            with self.subTest(kind=kind):
                result = self.run_receipt("REFEREE_VERDICT=red\nREFEREE_RED=" + witness + "\n", 1)
                self.assertEqual((result["gate"], result["referee"], result["verdict"]), ("fail", "red", "fail"))
                self.assertEqual(result["cause"], result["gate_cause"])
                self.assertIn("gate test failure", result["gate_cause"])
                self.assertEqual(result["referee_case"], witness)
                self.assertEqual(result["referee_cause"], "referee: " + witness)
                self.assertEqual(result["referee_red_kind"], kind)

    def test_hold_and_timeout_retain_both_causes(self):
        for verdict, marker, code, detail in [
                ("hold", "HOLD", 2, "missing-output: case-0002 printed no record"),
                ("hold", "HOLD", 2, "duplicate-result: case-0003 printed more than one record"),
                ("timeout", "TIMEOUT", 3, "case-0002 ran out of time"),
                ("timeout", "TIMEOUT", 3, "build exceeded its time limit")]:
            with self.subTest(detail=detail):
                result = self.run_receipt(f"REFEREE_VERDICT={verdict}\nREFEREE_{marker}={detail}\n", code)
                self.assertIn("gate test failure", result["gate_cause"])
                self.assertIn(detail, result["referee_cause"])
                self.assertEqual(result["referee"], verdict)
                self.assertIsNone(result["referee_red_kind"])

    def test_stderr_does_not_supply_a_missing_referee_witness(self):
        result = self.run_receipt("REFEREE_VERDICT=red\n", 1, "PASS", "REFEREE_RED=case-0099: mismatch\n")
        self.assertEqual(result["referee_case"], "")
        self.assertEqual(result["referee_red_kind"], "unknown")

if __name__ == "__main__":
    unittest.main()
