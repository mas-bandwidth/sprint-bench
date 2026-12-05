"""Lobster T01 returns its actual native vector and bit count to the parent."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import line_bridge


class NativeVectorTest(unittest.TestCase):
    slot = "t01-table-scalars"
    request = {"op": "decode", "params": {"unit": "t01pilot", "root": "Pilot",
               "lobster_native_result": True}, "input": {"bytes": "01"}}

    def test_preserves_any_vector_length_and_signed_count(self):
        for incoming in ([], ["7"], ["1", "2", "-3", "4"], ["1", "2", "-3", "4", "5"]):
            with self.subTest(values=incoming):
                reply = " ".join(["ok", "-1", *incoming])
                self.assertEqual(line_bridge.answer(self.slot, self.request, reply),
                                 {"ok": True, "value": {"bits": -1, "values": incoming}})
        self.assertEqual(line_bridge.tokens(self.slot, self.request), ["decode-result", "Pilot", "01"])

    def test_refusals_have_no_success_payload(self):
        self.assertEqual(line_bridge.answer(self.slot, self.request, "refuse wire_damaged"),
                         {"ok": False, "reason": "wire_damaged"})

    def test_existing_table_protocol_remains_available(self):
        original = dict(self.request, params={"unit": "t01pilot", "root": "Pilot"})
        self.assertEqual(line_bridge.tokens(self.slot, original), ["decode", "Pilot", "01"])
        self.assertEqual(line_bridge.answer(self.slot, original, "ok alpha=1 beta=2 gamma=-3 delta=4"),
                         {"ok": True, "value": {"alpha": 1, "beta": 2, "gamma": "-3", "delta": 4}})


if __name__ == "__main__":
    unittest.main()
