"""The trusted comparison receives both native bit counts, including erroneous ones."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import line_bridge

SLOT = "t04-table-strings-bytes"


class LobsterCountTests(unittest.TestCase):
    def test_encoder_reported_count(self):
        req = {"op": "encode", "params": {"lobster_return_bits": True}}
        for reported in (0, -1, 8):
            record = line_bridge.answer(SLOT, req, f"ok {reported} 00")
            self.assertEqual(record["value"], {"bytes": "00", "bits": reported})

    def test_decoder_reported_count(self):
        req = {"op": "decode", "params": {"lobster_return_bits": True}}
        for reported in (0, -1, 80):
            record = line_bridge.answer(SLOT, req, f"ok title=s: payload=b: seq=7 {reported}")
            self.assertEqual(record["value"]["bits"], reported)

    def test_legacy_flat_table_keeps_reply_shape(self):
        req = {"op": "decode", "params": {}}
        record = line_bridge.answer(SLOT, req, "ok title=s: payload=b: seq=7")
        self.assertEqual(record["value"], {"title": "", "payload": "", "seq": 7})


if __name__ == "__main__":
    unittest.main()
