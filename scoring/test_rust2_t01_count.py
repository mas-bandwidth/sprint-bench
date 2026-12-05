import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "tools"))
import line_bridge

class RustDecodedBits(unittest.TestCase):
    def test_count_is_reported_by_rust(self):
        slot = "t01-table-scalars"
        request = dict(slot=slot, op="decode", params={"unit":"t01pilot", "root":"Pilot", "rust_decode_bits":True},
                       input={"bytes":"aa"})
        self.assertEqual(line_bridge.tokens(slot, request), ["decode-bits", "Pilot", "aa"])
        reply = "ok alpha=0 beta=0 gamma=0 delta=0 123"
        self.assertEqual(line_bridge.answer(slot, request, reply)["value"]["bits"], 123)
        self.assertEqual(line_bridge.answer(slot, request, "refuse kind_mismatch"),
                         {"ok":False, "reason":"kind_mismatch"})

    def test_slot_marker_is_observed_without_substituting_a_constant(self):
        slot = "t01-table-scalars"
        req = {"slot": slot, "op": "rust-slot-marker", "input": {}, "params": {}}
        self.assertEqual(line_bridge.tokens(slot, req), ["rust-slot-marker"])
        for marker in ("t01-table-scalars", "other slot", "", "δ"):
            payload = marker.encode().hex() or "-"
            self.assertEqual(line_bridge.answer(slot, req, "ok " + payload),
                             {"ok": True, "value": {"slot": marker}})
        for bad in ("ok", "ok zz", "ok 6", "ok aa bb"):
            with self.assertRaises(ValueError):
                line_bridge.answer(slot, req, bad)

    def test_ordinary_table_decode_keeps_its_shape(self):
        slot = "t01-table-scalars"
        request = dict(slot=slot, op="decode", params={"unit":"t01pilot", "root":"Pilot"}, input={"bytes":"aa"})
        self.assertEqual(line_bridge.tokens(slot, request), ["decode", "Pilot", "aa"])
        self.assertNotIn("bits",line_bridge.answer(slot, request, "ok alpha=0 beta=0 gamma=0 delta=0")["value"])

if __name__ == "__main__":
    unittest.main()
