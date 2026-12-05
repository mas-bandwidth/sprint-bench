"""Pure tests for tabulate.py on a temporary tree: attempt numbering, digests, superseded trees. No network."""
import json, tempfile, unittest
from pathlib import Path
import tabulate as tb


class TabulateTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); d = Path(self.td.name)
        self.root, self.keep = d / "sb", d / "keep"
        (self.root / "cards" / "c2").mkdir(parents=True)
        (self.root / "cards" / "c2" / "x.md").write_text("---\nlanguage: c2\n---\nPATHS: b.c, a.c\n")
        (self.root / "panel.json").write_text(json.dumps({"cards": [{"card": "c2/x", "brief_sha256": "B"}]}))
        tree = self.keep / "c2_s1"; tree.mkdir(parents=True); (tree / "a.c").write_text("A")
        self.runs = d / "runs"; self.runs.mkdir()

    def tearDown(self):
        self.td.cleanup()

    def write(self, name, entries):
        p = self.runs / f"{name}.json.jsonl"
        p.write_text("".join(json.dumps(e) + "\n" for e in entries)); return str(p)

    def entry(self, verdict, submission="made"):
        return {"card": "c2/x", "slot": "s1", "revision": 1, "verdict": verdict, "cause": "c\tx", "gate": "fail",
                "referee": "red", "seconds": 1.0, "submission": submission}

    def test_hold_rerun_is_not_a_second_attempt_and_fail_rerun_is(self):
        a = self.write("arm", [self.entry("hold", "none: harness"), self.entry("fail")])
        b = self.write("arm.rerun1", [self.entry("pass")])
        out = tb.rows("arm", "h", "m", "hn", [a, b], self.root, self.keep)
        self.assertEqual([r[3] for r in out], ["1", "1", "2"])
        self.assertEqual([r[13] for r in out][:2], ["", "superseded"])
        self.assertEqual(out[1][9], "c x")
        self.assertEqual(out[2][2], "B")

    def test_digest_marks_missing_and_sorts(self):
        d = tb.tree_digest(self.keep / "c2_s1", tb.paths_of(self.root / "cards" / "c2" / "x.md"))
        import hashlib
        want = hashlib.sha256((hashlib.sha256(b"A").hexdigest() + "  a.c\nMISSING  b.c\n").encode()).hexdigest()
        self.assertEqual(d, want)


if __name__ == "__main__":
    unittest.main()
