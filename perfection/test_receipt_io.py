"""Synthetic privacy and compatibility checks for public proof receipts."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check
import prove
import receipt_io

MARK = "synthetic-private-note"
CARD = "python2/ranged-integers"


class ReceiptBoundary(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.public = self.tmp / "checkout/perfection/receipts"
        self.archive = self.tmp / "private"
        self.prover = prove.Prover(self.tmp / "checkout", self.public, private_out=self.archive)
        self.card = prove.load_card(prove.ROOT, CARD)

    def raw(self, name, verdict="fail", gate="pass", referee="red"):
        return self.prover.receipt(self.card, name, "empty" if name == "base-red" else "a" * 64, {}, {
            "verdict": {"verdict": verdict, "gate": gate, "referee": referee, "cause": MARK,
                        "referee_case": MARK, "referee_diagnostic": MARK},
            "referee_cases": {"cases": [{"case": self.card["case_ids"][0], "exit": "0", "detail": MARK}],
                              "build": MARK},
            "red_kind": "named-mismatch", "output_tail": MARK, "stderr_tail": MARK
        }, MARK, {"named_case": {"detail": MARK}, "named_cases": [{"detail": MARK}],
                  "mutation": {"diff": MARK, "edit": {"after": MARK}}, "attempts": [{"cause": MARK}],
                  "observed": MARK, "unknown_future_field": MARK, "meets_bar": True, "found": True})

    def test_public_projection_and_private_replay(self):
        raw = self.raw("mutant-red")
        self.prover.write(self.card, "mutant-red", raw)
        public_file = self.prover.path(self.card, "mutant-red")
        text = public_file.read_text()
        pub = json.loads(text)
        self.assertNotIn(MARK, text)
        self.assertEqual(pub["case_ids"], self.card["case_ids"][:1])
        self.assertEqual(pub["verdict"], {"verdict": "fail", "gate": "pass", "referee": "red"})
        allowed = {"receipt","raw_sha256","card","slot","revision","base","brief_sha256","cases_sha256",
                   "pinned_cases_sha256","case_list_sha256","scoring_sha256","panel","reference_sha256",
                   "verdict","case_ids","red_kind","meets_bar","found","host"}
        if self.prover.commit:
            allowed.add("checkout")
        self.assertEqual(set(pub), allowed)
        archived = self.archive / (pub["raw_sha256"] + ".json")
        self.assertEqual(json.loads(archived.read_bytes()), raw)
        self.assertEqual(archived.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.prover.existing(self.card, "mutant-red", "a"*64),raw)
        self.assertTrue(self.prover.check_public(self.card, "mutant-red"))
        public_file.write_text(json.dumps(dict(pub, stale_private_field=MARK)))
        before = public_file.read_bytes()
        self.assertFalse(self.prover.check_public(self.card, "mutant-red"))
        self.assertEqual(public_file.read_bytes(), before)
        self.assertIsNone(self.prover.existing(self.card,"mutant-red","a"*64))
        public_file.write_text(json.dumps(dict(pub, found=1)))
        self.assertIsNone(self.prover.existing(self.card, "mutant-red", "a" * 64))
        public_file.write_text(text)
        archived.write_text("{}")
        self.assertIsNone(self.prover.existing(self.card,"mutant-red","a"*64))

    def test_preflight_binds_the_regular_file_bytes(self):
        name = "mutant-red"
        self.prover.write(self.card, name, self.raw(name))
        path = self.prover.path(self.card, name)
        canonical = path.read_bytes()
        self.assertEqual(self.prover.check_public(self.card, name), hashlib.sha256(canonical).hexdigest())

        reformatted = json.dumps(json.loads(canonical), indent=4).encode() + b"\n"
        self.assertNotEqual(reformatted, canonical)
        path.write_bytes(reformatted)
        self.assertIsNone(self.prover.check_public(self.card, name))
        self.assertEqual(path.read_bytes(), reformatted)

        target = self.tmp / "regular-copy.json"
        target.write_bytes(canonical)
        path.unlink()
        path.symlink_to(target)
        self.assertIsNone(self.prover.check_public(self.card, name))
        path.unlink()
        os.mkfifo(path)
        self.assertIsNone(self.prover.check_public(self.card, name))

    def test_unknown_scalar_types_and_values_are_never_published(self):
        name = "mutant-red"
        original = self.raw(name)
        for field,bad in (("red_kind",MARK),("reference_sha256",MARK),("gate_caught_mutant",1),
                          ("found","true"),("panel","b"*64),("revision",True),("base_kind",MARK)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.prover.write(self.card,name,dict(original, **{field:bad}))
        for bad_verdict in (MARK, {"verdict":MARK,"gate":"pass","referee":"red"},
                            {"verdict":"fail","gate":["pass"],"referee":"red"}):
            with self.assertRaises(ValueError):
                self.prover.write(self.card,name,dict(original,verdict=bad_verdict))
        for case in ("case-99999999",MARK,{"case":MARK}):
            with self.assertRaises(ValueError):
                self.prover.write(self.card,name,dict(original,referee_cases={"cases":[{"case":case}]}))
        self.assertFalse(self.prover.path(self.card,name).exists())

    def test_host_is_a_neutral_platform_label_and_nothing_else(self):
        self.assertIn(self.prover.host, receipt_io.HOSTS)
        self.assertIn(self.raw("mutant-red")["host"], receipt_io.HOSTS)
        for name in ("bench-a.example.org", "bench-b", "bench-e", "bench-c", "", None, 1, "Linux-x86_64"):
            if name is not None:
                with self.subTest(host=name), self.assertRaises(ValueError):
                    prove.Prover(self.prover.root, self.public, private_out=self.archive, host=name)
            with self.subTest(raw_host=name), self.assertRaises(ValueError):
                self.prover.write(self.card, "mutant-red", dict(self.raw("mutant-red"), host=name))
        self.assertFalse(self.prover.path(self.card, "mutant-red").exists())
        self.prover.write(self.card, "mutant-red", self.raw("mutant-red"))
        pub = json.loads(self.prover.path(self.card, "mutant-red").read_text())
        self.assertIn(pub["host"], receipt_io.HOSTS)
        with self.assertRaises(ValueError):
            receipt_io.check_public(dict(pub, host="bench-a.example.org"))

    def test_check_public_refuses_raw_output_and_expected_values(self):
        self.prover.write(self.card, "mutant-red", self.raw("mutant-red"))
        pub = json.loads(self.prover.path(self.card, "mutant-red").read_text())
        receipt_io.check_public(pub)
        for field, value in (("detail", "mismatch: expected {} got {}"), ("output_tail", MARK),
                             ("stderr_tail", MARK), ("reference_source", "/".join(("", "home", "x", "keep"))), ("utc", "2026-12-05T00:00:00Z"),
                             ("named_case", {"case": "case-0001", "detail": MARK}), ("verdict", {"verdict": "fail", "cause": MARK}),
                             ("case_ids", [MARK]), ("mutants", [{"verdict": "fail", "diff": MARK}]), ("red_kind", MARK)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                receipt_io.check_public(dict(pub, **{field: value}))

    def test_legacy_projection_keeps_only_safe_fields(self):
        raw = dict(self.raw("mutant-red"), host="bench-a.example.org")
        data = receipt_io.encode(raw)
        pub = receipt_io.legacy_projection(raw, data)
        text = json.dumps(pub)
        self.assertNotIn(MARK, text)
        self.assertNotIn("bench-a", text)
        self.assertEqual(pub["host"], "linux-x86_64")
        self.assertEqual(pub["raw_sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(pub["verdict"], {"verdict": "fail", "gate": "pass", "referee": "red"})
        self.assertEqual(pub["case_ids"], self.card["case_ids"][:1])

    def test_every_committed_receipt_holds_only_safe_fields(self):
        receipts = sorted((prove.ROOT / "perfection/receipts").rglob("*.json"))
        self.assertTrue(receipts)
        for path in receipts:
            with self.subTest(receipt=str(path.relative_to(prove.ROOT))):
                receipt_io.check_public(json.loads(path.read_text(encoding="utf-8")))

    def test_archive_separation(self):
        for path in (self.public, self.public/'raw', self.prover.root, self.prover.root/'raw', self.tmp):
            with self.assertRaises(ValueError):
                prove.Prover(self.prover.root,self.public,private_out=path)
        link=self.tmp/'link'
        link.symlink_to(self.prover.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            prove.Prover(self.prover.root,self.public,private_out=link/'diagnostics')

    def test_check_accepts_valid_projected_seven(self):
        for name in prove.BAR:
            good = name in ('reference-green','control-good')
            held = name in ('control-missing-silent','control-duplicate-reply-twice')
            raw = self.raw(name, 'pass' if good else 'hold' if held else 'fail',
                           'fail' if name=='base-red' else 'pass', 'green' if good else 'hold' if held else 'red')
            raw["base_kind"] = "red"
            raw["matches_bar"] = True
            self.prover.write(self.card,name,raw)
        ev={"root":self.prover.root,"scoring":self.card["scoring_sha256"],"rows":{CARD:self.card}}
        got=check.receipts(ev,CARD)
        self.assertTrue(prove.same_reference(got))
        self.assertTrue(all(prove.meets(name,item) for name,item in got.items()))
        ev.update(served={}, runs=[], verdicts=[], held=[], ranks={}, selection={}, external={})
        record = check.derive(ev, CARD)
        self.assertEqual(record["bar"]["proved"]["status"], "pass")
        self.assertEqual(record["bar"]["judge_isolation"]["status"], "pass")
        self.assertEqual(check.problems(record, ev), [])
