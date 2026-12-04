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
        self.assertEqual(run_card.combine("timeout", "red"), "fail")   # a witnessed red stands
        self.assertEqual(run_card.combine("pass", "not-run"), "hold")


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

    def score(self, judge):
        """Run score.main with the build and every case stood in by the ledger's own expected
        reply, and the judge process replaced by `judge` (None runs the real judge)."""
        import contextlib
        import io
        import json
        import tempfile
        import score
        sys.path.insert(0, str(Path(score.__file__).parent / "tools"))
        import compare_cases
        rows = compare_cases.cases(self.SLOT, panel.ROOT / "scoring" / "cases" / (self.SLOT + ".jsonl"))
        expected = {payload: want for payload, want in rows}
        self.assertEqual(len(expected), 10)

        def fake_case(argv, cwd, env, timeout_sec, request=None, protected=()):
            if not request:  # the build
                return "0\n", False, b"", b""
            reply = json.dumps(expected[Path(request).read_bytes()], separators=(",", ":")).encode() + b"\n"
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
                        "cause": "gate test failure", "gate_output": "", "referee_output": "", "submission_sha256": None}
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
        self.assertEqual(len(cards), len(list((panel.ROOT / "cards").glob("*/*.md"))))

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


if __name__ == "__main__":
    unittest.main()
