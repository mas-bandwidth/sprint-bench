"""p02-int-bits through the shared tools/line_bridge.py: value text, widths, value lists,
and a candidate's raised error.

A raised error must fail the case the same way in every referee: the driver answers the
one word "raise", the bridge turns it into a record that never equals an expected one,
and the scorer grades it a completed wrong answer (red, "mismatch"), never a hold.
Pure function calls plus runs of the real bridge over stand-in shell drivers: no real
time, sockets or network.
"""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import compare_cases as cc  # noqa: E402
import line_bridge as lb  # noqa: E402

P02 = "p02-int-bits"


def schema(*fields):
    return {"schema": {"type": "T", "fields": [{"name": n, "kind": "bits", "width": w} for n, w in fields]}}


def req(op, params, data):
    return {"v": 1, "slot": P02, "op": op, "params": params, "input": data}


def outcome(status, out, err, expected):
    with tempfile.TemporaryDirectory() as td:
        result = Path(td)
        (result / "exit").write_text(f"{status}\n")
        (result / "truncated").write_text("false\n")
        (result / "stdout").write_bytes(out)
        (result / "stderr").write_bytes(err)
        return cc.case_outcome(result, expected, via_bridge=True)


def run_bridge(script, request):
    with tempfile.TemporaryDirectory() as td:
        driver = Path(td) / "driver"
        driver.write_text("#!/bin/sh\n" + script + "\n")
        driver.chmod(stat.S_IRWXU)
        done = subprocess.run([sys.executable, "-I", str(ROOT / "tools/line_bridge.py"), P02, str(driver)],
                              input=json.dumps(request).encode(), capture_output=True,
                              env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")})
    return done


class P02TokensTest(unittest.TestCase):
    def test_value_text_is_passed_as_given(self):
        r = req("encode", schema(("a", "7"), ("b", "9")), {"a": "007", "b": ""})
        self.assertEqual(lb.tokens(P02, r), ["encode", "7,9", "007,"])
        r = req("encode", schema(("a", "7"), ("b", "9")), {"a": "-1", "b": "12a"})
        self.assertEqual(lb.tokens(P02, r), ["encode", "7,9", "-1,12a"])

    def test_widths_outside_one_to_sixty_four_reach_the_driver(self):
        self.assertEqual(lb.tokens(P02, req("decode", schema(("a", "7"), ("z", "0")), {"bytes": "05"})),
                         ["decode", "7,0", "05"])
        self.assertEqual(lb.tokens(P02, req("encode", schema(("a", "5"), ("w", "65")), {"a": "1", "w": "0"})),
                         ["encode", "5,65", "1,0"])

    def test_a_value_list_can_differ_from_the_field_count(self):
        params = dict(schema(("a", "7"), ("b", "9")), value_list=True)
        self.assertEqual(lb.tokens(P02, req("encode", params, {"values": ["1", "2", "3"]})),
                         ["encode", "7,9", "1,2,3"])
        self.assertEqual(lb.tokens(P02, req("encode", params, {"values": ["1"]})), ["encode", "7,9", "1"])
        # a row without the flag is read by field name, exactly as before
        self.assertEqual(lb.tokens(P02, req("encode", schema(("a", "7"), ("b", "9")), {"b": "2", "a": "1"})),
                         ["encode", "7,9", "1,2"])

    def test_a_raise_reply_is_a_record_no_expectation_equals(self):
        r = req("encode", schema(("a", "7")), {"a": "1"})
        self.assertEqual(lb.answer(P02, r, "raise"), {"ok": False, "raised": True})
        self.assertEqual(lb.answer(P02, req("decode", schema(("a", "7")), {"bytes": "01"}), "raise"),
                         {"ok": False, "raised": True})

    def test_wrong_decode_bits_is_a_named_refusal(self):
        r = req("decode", schema(("a", "7")), {"bytes": "01"})
        self.assertEqual(lb.answer(P02, r, "refuse wrong_decode_bits"),
                         {"ok": False, "reason": "wrong_decode_bits"})


class P02RaiseThroughTheRealBridgeTest(unittest.TestCase):
    REQUEST = req("encode", schema(("a", "7")), {"a": "128"})
    REFUSAL = {"ok": False, "reason": "range"}

    def test_a_raised_error_is_red_mismatch(self):
        done = run_bridge("echo raise", self.REQUEST)
        self.assertEqual(done.returncode, 0)
        self.assertEqual(json.loads(done.stdout), {"ok": False, "raised": True})
        self.assertEqual(outcome(done.returncode, done.stdout, done.stderr, self.REFUSAL), ("wrong", "mismatch"))
        accept = {"ok": True, "value": {"bytes": "01", "bits": 7}}
        self.assertEqual(outcome(done.returncode, done.stdout, done.stderr, accept), ("wrong", "mismatch"))

    def test_the_driver_sees_the_token_line(self):
        done = run_bridge('test "$*" = "encode 7 128" && read line && test "$line" = "encode 7 128" '
                          '&& echo refuse range', self.REQUEST)
        self.assertEqual(done.returncode, 0)
        self.assertEqual(outcome(done.returncode, done.stdout, done.stderr, self.REFUSAL), ("ok", ""))


if __name__ == "__main__":
    unittest.main()
