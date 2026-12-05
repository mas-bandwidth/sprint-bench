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
        (self.root / "panel.json").write_text(json.dumps({"scoring_sha256": "S", "cards": [{"card": "c2/x", "brief_sha256": "B", "cases_sha256": "C"}]}))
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
        col = {c: i for i, c in enumerate(tb.COLUMNS)}
        self.assertEqual([r[col["attempt"]] for r in out], ["1", "1", "2"])
        self.assertEqual([r[col["kind"]] for r in out], ["first", "re-run after hold", "second attempt"])
        self.assertEqual([r[col["re_run_of"]] for r in out], ["", "h/arm:1", "h/arm:2"])
        self.assertEqual([r[col["kept_tree_sha256"]] for r in out][:2], ["", "superseded"])
        self.assertEqual(out[1][col["cause"]], "c x")
        self.assertEqual([out[2][col[k]] for k in ("brief_sha256", "cases_sha256", "scoring_sha256")], ["B", "C", "S"])

    def test_format_failure_did_not_reach_scorer_and_f4_is_void(self):
        fmt = dict(self.entry("fail", "none: the model's reply is not a file map"), card="c2/x")
        a = self.write("arm", [fmt])
        col = {c: i for i, c in enumerate(tb.COLUMNS)}
        out = tb.rows("arm", "h", "m", "hn", [a], self.root, self.keep)
        self.assertEqual((out[0][col["verdict"]], out[0][col["reached_scorer"]]), ("hold", "no"))
        self.assertTrue(out[0][col["cause"]].startswith("harness-reply: "))
        cs = dict(self.entry("fail"), card="csharp2/x", gate_output="dotnet [build Prog.csproj -v q] failed: signal: killed")
        self.assertTrue(tb.f4_dotnet_hang("agent", cs))
        self.assertFalse(tb.f4_dotnet_hang("agent", dict(cs, card="c2/x")))

    def test_referee_case_timeout_is_a_timeout_not_a_fail(self):
        a = self.write("arm", [dict(self.entry("fail"), cause="referee: case-0000: exit=timeout case exited nonzero")])
        col = {c: i for i, c in enumerate(tb.COLUMNS)}
        out = tb.rows("arm", "h", "m", "hn", [a], self.root, self.keep)
        self.assertEqual(out[0][col["verdict"]], "timeout")

    def test_rescore_is_the_same_attempt(self):
        a = self.write("arm", [self.entry("fail")])
        rs = Path(self.td.name) / "rescore.jsonl"
        rs.write_text(json.dumps({"arm": "arm", "card": "c2/x", "slot": "s1", "verdict": "pass", "cause": "",
                                  "scoring_sha256": "S3", "seconds": 2}) + "\n")
        col = {c: i for i, c in enumerate(tb.COLUMNS)}
        out = tb.rows("arm", "h", "m", "hn", [a], self.root, self.keep, str(rs))
        self.assertEqual([r[col["kind"]] for r in out], ["first", "re-score"])
        self.assertEqual(out[1][col["attempt"]], "1"); self.assertEqual(out[1][col["re_run_of"]], "h/arm:1")
        self.assertEqual(out[1][col["scoring_sha256"]], "S3")

    def test_digest_marks_missing_and_sorts(self):
        d = tb.tree_digest(self.keep / "c2_s1", tb.paths_of(self.root / "cards" / "c2" / "x.md"))
        import hashlib
        want = hashlib.sha256((hashlib.sha256(b"A").hexdigest() + "  a.c\nMISSING  b.c\n").encode()).hexdigest()
        self.assertEqual(d, want)


if __name__ == "__main__":
    unittest.main()
