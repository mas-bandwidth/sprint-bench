#!/usr/bin/env python3
"""Tests of the trial's pure parts. No real time, no sockets, no network, no subprocess."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import keyproxy, trial


class Proxy(unittest.TestCase):
    def test_usage_reads_both_cache_shapes(self):
        self.assertEqual(keyproxy.usage_of({"usage": {"prompt_tokens": 100, "prompt_cache_hit_tokens": 40, "completion_tokens": 7}}), (100, 40, 7))
        self.assertEqual(keyproxy.usage_of({"usage": {"prompt_tokens": 100, "prompt_tokens_details": {"cached_tokens": 30}, "completion_tokens": 1}}), (100, 30, 1))
        self.assertIsNone(keyproxy.usage_of({"choices": []}))
        self.assertEqual(keyproxy.usage_of({"usage": {"prompt_tokens": 5, "prompt_cache_hit_tokens": 9}}), (5, 5, 0))

    def test_cost_upper_bound_never_below_listed(self):
        listed, upper = keyproxy.cost(1_000_000, 900_000, 1_000_000)
        self.assertAlmostEqual(listed, 0.1 * 0.30 + 0.9 * 0.006 + 1.20)
        self.assertAlmostEqual(upper, 0.30 + 1.20)
        self.assertGreaterEqual(upper, listed)

    def test_stop_rule_reserves_for_calls_in_flight(self):
        self.assertTrue(keyproxy.may_start(0, 0, 75, 5))
        self.assertTrue(keyproxy.may_start(69.75, 0, 75, 5))
        self.assertFalse(keyproxy.may_start(69.76, 0, 75, 5))
        self.assertFalse(keyproxy.may_start(69.0, 4, 75, 5))
        self.assertTrue(keyproxy.may_start(68.0, 4, 75, 5))

    def test_stream_usage_takes_the_last_record(self):
        lines = [b'data: {"choices":[{"delta":{"content":"a"}}]}\n', b'data: {"usage":{"prompt_tokens":3,"completion_tokens":1}}\n',
                 b'data: {"choices":[],"usage":{"prompt_tokens":9,"completion_tokens":4,"prompt_cache_hit_tokens":2}}\n', b"data: [DONE]\n"]
        self.assertEqual(keyproxy.stream_usage(lines), (9, 2, 4))
        self.assertIsNone(keyproxy.stream_usage([b'data: {"usage": broken\n']))


def step(exit=None, kind="ran"):
    return {"name": "x", "kind": kind, "exit": exit, "out": "", "seconds": 1}


class Verdicts(unittest.TestCase):
    def test_statuses(self):
        kinds = {0: "green", 1: "red", 122: "red-build", 123: "hold", 124: "timeout", 2: "hold", 137: "hold", 255: "hold"}
        for code, kind in kinds.items():
            self.assertEqual(trial.judge_exit(step(code), "gate")["kind"], kind, code)
        self.assertEqual(trial.judge_exit(step(kind="timeout"), "gate")["kind"], "timeout")
        self.assertEqual(trial.judge_exit(step(kind="wall-error"), "gate")["kind"], "hold")
        self.assertEqual(trial.judge_exit(None, "gate")["kind"], "hold")

    def test_hold_and_timeout_beat_red_and_pass_needs_both(self):
        g = lambda k: {"kind": k, "why": k}
        self.assertEqual(trial.verdict_of(g("green"), g("green"))[0], "pass")
        self.assertEqual(trial.verdict_of(g("green"), g("red"))[0], "fail")
        self.assertEqual(trial.verdict_of(g("red"), g("green"))[0], "fail")
        self.assertEqual(trial.verdict_of(g("red-build"), g("red-build"))[0], "fail")
        self.assertEqual(trial.verdict_of(g("red"), g("hold"))[0], "hold")
        self.assertEqual(trial.verdict_of(g("hold"), g("green"))[0], "hold")
        self.assertEqual(trial.verdict_of(g("red"), g("timeout"))[0], "timeout")
        self.assertEqual(trial.verdict_of(g("timeout"), g("hold"))[0], "timeout")

    def test_bench_job_error_is_a_hold(self):
        gate, referee = trial.grade_two({"error": "ssh lost", "steps": []})
        self.assertEqual((gate["kind"], referee["kind"]), ("hold", "hold"))
        gate, referee = trial.grade_two({"steps": [step(0) | {"name": "gate"}]})
        self.assertEqual((gate["kind"], referee["kind"]), ("green", "hold"))

    def test_paths(self):
        self.assertEqual(trial.paths_of("tier: pro\nPATHS: a/b.c, d/\nNEEDS: none\n"), ["a/b.c", "d/"])
        self.assertTrue(trial.in_paths("a/b.c", ["a/b.c"]))
        self.assertTrue(trial.in_paths("d/x.go", ["d/"]))
        self.assertFalse(trial.in_paths("a/b.cc", ["a/b.c"]))
        self.assertFalse(trial.in_paths("dd/x.go", ["d/"]))

    def test_strict_go_reds_only_on_a_named_failure(self):
        s = trial.strict_go("go test ./x/")
        self.assertIn('grep -q -e "^--- FAIL"', s)
        self.assertTrue(s.rstrip().endswith("exit 123"))


if __name__ == "__main__":
    unittest.main()
