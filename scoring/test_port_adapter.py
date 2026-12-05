import unittest
import tempfile
from pathlib import Path

import port_adapter as port


class TranscriptTest(unittest.TestCase):
    def test_go_atan2_declared_domain(self):
        meta = {"card_id":"port/fixed/go2/atan2", "revision":"2"}
        limit = (1 << 63) - 1
        for y, x in [(limit,-limit),(-limit,limit),(0,0)]:
            self.assertEqual(len(port.checked_rows(meta, f"atan2 {y} {x} => sample".encode())), 1)
        for y, x in [(-limit-1,0),(0,-limit-1),(limit+1,0),("no",0)]:
            with self.assertRaisesRegex(ValueError, "outside declared input domain"):
                port.checked_rows(meta, f"atan2 {y} {x} => sample".encode())

    def test_zig_atan2_declared_domain(self):
        meta = {"card_id": "port/fixed/zig/atan2", "revision": "2"}
        limit = (1 << 63) - 1
        port.checked_rows(meta, f"atan2 {-limit} {limit} => sample".encode())
        for y, x in [(-limit - 1, 0), (0, -limit - 1), (limit + 1, 0), (0, limit + 1)]:
            with self.subTest(y=y, x=x):
                record = f"atan2 {y} {x} => sample".encode()
                with self.assertRaisesRegex(ValueError, "Zig atan2 fixture outside"):
                    port.checked_rows(meta, record)
                port.checked_rows(dict(meta, revision="1"), record)

    def test_revision_specific_port_ledger(self):
        meta = {"library":"fixed", "unit":"atan2", "cases_sha256":"a"*64}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(port.private_ledger(root, meta), root/"fixed"/"vectors"/"atan2.vec")
            selected = root/"ledgers"/("a"*64 + ".vec")
            selected.parent.mkdir()
            selected.write_bytes(b"")
            self.assertEqual(port.private_ledger(root, meta), selected)

    def test_compare_all_complete_responses(self):
        rows = port.case_rows(b"# comment\nfirst => ~1.00 same\nsecond => text\n")
        self.assertEqual(port.judge("x", rows, 0, b"GOT 1.0005 same\nGOT text\nTRANSCRIPT x: 2 lines\n"),
                         ("green", "", []))
        self.assertEqual(port.judge("x", rows, 0, b"GOT nan same\nGOT text\nTRANSCRIPT x: 2 lines\n"),
                         ("red", "mismatch", ["case-0000"]))

    def test_bad_envelopes_hold_before_mismatch(self):
        rows = [("a","1"),("b","2")]
        for reply, cause in [
            (b"GOT wrong\nTRANSCRIPT x: 1 lines\n", "missing-output"),
            (b"GOT wrong\nGOT 2\nGOT extra\nTRANSCRIPT x: 2 lines\n", "duplicate-result"),
            (b"GOT 1\nGOT 2\nTRANSCRIPT x: 2 lines\nTRANSCRIPT x: 2 lines\n","duplicate-result"),
            (b"GOT wrong\nGOT 2\nTRANSCRIPT x: 9 lines\n","malformed-output"),
            (b"GOT wrong\nGOT 2\nTRANSCRIPT z: 2 lines\n","malformed-output"),
            (b"GOT wrong\nnoise\nGOT 2\nTRANSCRIPT x: 2 lines\n","malformed-output")]:
            with self.subTest(cause=cause):
                self.assertEqual(port.judge("x", rows, 0, reply), ("hold",cause,[]))
        self.assertEqual(port.judge("x",rows,127,b""), ("hold","missing-tool",[]))

    def test_private_inputs_validated(self):
        for data in [b"",b"# only",b"expected only",b"x => 1 => 2"]:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    port.case_rows(data)

    def test_godot_banner_leaves_one_blank_line(self):
        rows = [("a", "1")]
        output = b"\nGOT 1\nTRANSCRIPT x: 1 lines\n"
        self.assertEqual(port.judge("x", rows, 0, output, godot_banner=True), ("green", "", []))
        self.assertEqual(port.judge("x", rows, 0, output), ("hold", "malformed-output", []))
        self.assertEqual(port.judge("x", rows, 0, b"\n" + output, godot_banner=True),
                         ("hold", "malformed-output", []))

    def test_tolerant_tokens_only_when_requested(self):
        self.assertFalse(port.tokens_match("1.0","1"))
        self.assertFalse(port.tokens_match("inf","~1"))
        self.assertFalse(port.tokens_match("","0"))
        self.assertTrue(port.tokens_match("a 1.0001","a ~1"))


if __name__ == "__main__":
    unittest.main()
