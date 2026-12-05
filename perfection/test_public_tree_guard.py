"""The public tree guard refuses private scoring material: red when it is planted, green on this tree."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import public_tree_guard as guard  # noqa: E402

# A sample private ledger row: a scored case with its expected reply (synthetic values).
ROW = {"canary": "sprint-cards-00000000-0000-0000-0000-000000000000", "slot": "t07-table-fixed-counted-arrays",
       "case": "hidden-0001", "request": {"v": 1, "slot": "t07-table-fixed-counted-arrays", "op": "decode",
                                          "params": {}, "input": {"bytes": "00"}},
       "expected": {"ok": False, "reason": "wire"}, "score_ready": True}
PUBLIC = b'{"case": "public-0", "request": {"op": "decode"}, "expected": {"ok": true}}\n'


class PublicTreeGuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.put("scoring/cases/p01-const-enum-flags.jsonl", PUBLIC)
        self.put(guard.ALLOWLIST, f"{hashlib.sha256(PUBLIC).hexdigest()}  scoring/cases/p01-const-enum-flags.jsonl\n")
        self.put("scoring/test_example.py", 'self.assertEqual(got["expected"], 1)\n')

    def put(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode() if isinstance(data, str) else data)

    def test_a_clean_tree_passes(self):
        self.assertEqual(guard.problems(self.root), [])

    def test_a_planted_private_ledger_is_refused(self):
        self.put("scoring/cases/zig/t07-table-fixed-counted-arrays.jsonl", json.dumps(ROW) + "\n")
        found = guard.problems(self.root)
        self.assertEqual(len(found), 1)
        self.assertIn("scoring/cases/zig/t07-table-fixed-counted-arrays.jsonl", found[0])

    def test_rows_hidden_elsewhere_are_refused(self):
        for rel, data in (("perfection/changes/notes.md", "context\n" + json.dumps(ROW) + "\n"),
                          ("fix/ledger.json", json.dumps({"rows": [ROW]}, indent=2)),
                          ("cards/zig/x.jsonl", json.dumps(ROW) + ",\n")):
            with self.subTest(rel=rel):
                self.put(rel, data)
                self.assertTrue(any(rel in line for line in guard.problems(self.root)))
                (self.root / rel).unlink()

    def test_a_declared_ledger_with_other_bytes_is_refused(self):
        self.put("scoring/cases/p01-const-enum-flags.jsonl", PUBLIC + json.dumps(ROW).encode() + b"\n")
        self.assertIn("is not the one in", "\n".join(guard.problems(self.root)))

    def test_archives_are_refused(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            info = tarfile.TarInfo("ledger.jsonl")
            body = json.dumps(ROW).encode()
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
        self.put("private-ledgers.tgz", gzip.compress(buf.getvalue()))
        self.put("innocent.bin", gzip.compress(b"x"))
        self.put("plain.tar", buf.getvalue())
        found = "\n".join(guard.problems(self.root))
        for rel in ("private-ledgers.tgz", "innocent.bin", "plain.tar"):
            self.assertIn(rel + ": an archive", found)

    def test_receipts_with_raw_output_or_a_host_name_are_refused(self):
        safe = {"receipt": "mutant-red", "card": "c2/packet-arrays", "host": "linux-x86_64",
                "verdict": {"verdict": "fail", "gate": "pass", "referee": "red"}, "case_ids": ["case-0001"]}
        self.put("perfection/receipts/c2/packet-arrays/mutant-red.json", json.dumps(safe))
        self.assertEqual(guard.problems(self.root), [])
        for bad in ({"host": "spacegame.losangeles"},
                    {"named_case": {"case": "case-0001", "detail": "mismatch: expected {} got {}"}},
                    {"stderr_tail": "x"}):
            with self.subTest(bad=bad):
                self.put("perfection/receipts/c2/packet-arrays/mutant-red.json", json.dumps(dict(safe, **bad)))
                self.assertEqual(len(guard.problems(self.root)), 1)

    def test_this_tree_is_clean(self):
        self.assertEqual(guard.problems(HERE.parent), [])


if __name__ == "__main__":
    unittest.main()
