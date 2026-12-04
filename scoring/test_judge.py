"""Tests for the gate judge and verdict rules. Run: python3 -m unittest discover scoring."""
import sys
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
        self.assertEqual(self.judge(0, text), "fail")  # exited 0 without running A
        self.assertEqual(self.judge(1, text), "hold")

    def test_one_terminal_result_per_test(self):
        text = out(f"--- PASS: {A} (0.1s)", f"--- FAIL: {A} (0.1s)", f"--- PASS: {B} (0.1s)")
        self.assertEqual(self.judge(1, text), "hold")

    def test_skip_is_not_a_pass(self):
        text = out(f"--- SKIP: {A} (0.0s)", f"--- PASS: {B} (0.1s)", "PASS")
        self.assertEqual(self.judge(0, text), "fail")

    def test_candidate_that_does_not_compile_is_red(self):
        text = out("./slot_f01-fixed-form-core.go:12:2: undefined: x",
                   "FAIL\tgithub.com/mas-bandwidth/schema/v3/internal/codegen/zig [build failed]")
        self.assertEqual(self.judge(1, text), "fail")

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


class ToolchainTest(unittest.TestCase):
    def test_lock_is_well_formed(self):
        rows = toolchains.scala_lock()
        self.assertEqual(len(rows), 41)
        for digest, rel in rows:
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            self.assertFalse(rel.startswith(("/", "http")))
        self.assertTrue(any(rel.endswith("scala3-compiler_3-3.10.1.jar") for _, rel in rows))
        self.assertTrue(any(rel.endswith("munit_3-1.2.1.jar") for _, rel in rows))

    def test_empty_cache_is_a_named_problem(self):
        self.assertIn("is not in the Scala cache", toolchains.scala_cache_problem(Path("/nonexistent-cache")))


class PanelTest(unittest.TestCase):
    def test_panel_json_matches_the_tree(self):
        recorded = panel.load()
        self.assertEqual(panel.build(recorded["version"])["digest"], recorded["digest"],
                         "panel.json is stale: python3 scoring/panel.py write <new version>")

    def test_every_card_is_listed_once(self):
        cards = [c["card"] for c in panel.load()["cards"]]
        self.assertEqual(len(cards), len(set(cards)))
        self.assertEqual(len(cards), len(list((panel.ROOT / "cards").glob("*/*.md"))))


if __name__ == "__main__":
    unittest.main()
