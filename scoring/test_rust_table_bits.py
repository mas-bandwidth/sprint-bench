"""The external comparison must observe the counts the Rust API actually returns."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import compare_cases
import line_bridge

SLOT = "t04-table-strings-bytes"


class RustTableBitsTest(unittest.TestCase):
    def test_completed_replies_keep_the_returned_count(self):
        for count in (0, 5, 8):
            with self.subTest(count=count):
                encoded = line_bridge.table_answer(SLOT, "encode", [str(count), "00"], True)
                decoded = line_bridge.table_answer(
                    SLOT, "decode", ["title=s:", "payload=b:", "seq=4", f"bits={count}"], True)
                self.assertEqual(encoded["value"], {"bytes": "00", "bits": count})
                self.assertEqual(decoded["value"], {"title": "", "payload": "", "seq": 4, "bits": count})

    def test_expectation_stays_in_parent_and_is_specific_to_rust(self):
        with tempfile.TemporaryDirectory() as temp:
            ledger = Path(temp) / "ledger.jsonl"
            request = {"v": 1, "slot": SLOT, "op": "decode", "params": {}, "input": {"bytes": "00"}}
            fields = {"title": "", "payload": "", "seq": 4}
            rows = [{"score_ready": True, "request": request, "expected": value}
                    for value in ({"ok": True, "value": fields}, {"ok": False, "reason": "wire_damaged"})]
            ledger.write_text("".join(json.dumps(row) + "\n" for row in rows))
            original = ledger.read_bytes()
            rust = compare_cases.cases(SLOT, ledger, "rust2")
            generic = compare_cases.cases(SLOT, ledger, "another")
            self.assertEqual(rust[0][0], generic[0][0])
            self.assertEqual(rust[0][1], {"ok": True, "value": {**fields, "bits": 8}})
            self.assertEqual(generic[0][1], {"ok": True, "value": fields})
            self.assertEqual(rust[1], generic[1])
            self.assertEqual(ledger.read_bytes(), original)
