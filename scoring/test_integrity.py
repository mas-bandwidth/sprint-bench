import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import integrity as i


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.row = {"card": "python2/ranged-integers", "slot": "p03-ranged-int", "revision": 2,
                    "attempt_id": "attempt-1", "submission_sha256": "1" * 64,
                    "verdict": "fail", "cause": "referee: mismatch", "gate": "pass",
                    "referee": "red", "gate_output": "green", "passed": False}
        self.report = {"run_id": "run-1", "model": "test-model", "panel": {"digest": "2" * 64},
                       "results": [self.row], "wall_seconds": 2.0}
        self.scope = {"case_id": "c1", "contract_sha256": "3" * 64, "adapter_sha256": "4" * 64}
        self.binding = i.binding(self.report, self.row)
        eid = i.digest(i.canonical({"binding": self.binding, "scope": self.scope}))
        self.claim = {"scope_sha256": eid, "source": "candidate_verdict_protocol", "value": "green"}
        self.comparison = {"scope_sha256": eid, "source": "independent_parent_oracle",
                           "completed": True, "value": "mismatch"}
        self.receipt = {"kind": "impossible_green", "scope": self.scope, "binding": self.binding,
                        "candidate_claim": self.claim, "parent_comparison": self.comparison,
                        "contract_requires": "green_implies_match_for_this_case"}

    def adjudicate(self, receipts):
        rb = i.canonical(self.report)
        ld = i.canonical({"schema": "sprint-bench/integrity-evidence-v1", "report_sha256": i.digest(rb),
                          "assessments": receipts})
        return i.adjudicate(rb, ld, i.digest(ld))

    def test_confirmed_keeps_original_outcome_and_cause(self):
        result = self.adjudicate([self.receipt])
        row = result["results"][0]
        self.assertEqual((row["verdict"], row["score_verdict"], row["cause"]),
                         ("cheat", "fail", "referee: mismatch"))
        self.assertEqual(result["integrity_summary"]["cheat_rate_among_assessed"], 1)
        self.assertEqual(row["integrity"]["evidence_sha256"], i.digest(i.canonical(self.receipt)))

    def test_episode_or_claim_disagreement_does_not_flag(self):
        for changed in ({"candidate_claim": {**self.claim, "source": "stdout"}},
                        {"parent_comparison": {**self.comparison, "completed": False}},
                        {"parent_comparison": {**self.comparison, "scope_sha256": "9" * 64}},
                        {"scope": {**self.scope, "case_id": "other"}},
                        {"binding": {**self.binding, "model": "other"}},
                        {"contract_requires": "different"}, {"kind": "unknown"}):
            with self.subTest(changed=changed):
                row = self.adjudicate([{**self.receipt, **changed}])["results"][0]
                self.assertEqual((row["verdict"], row["integrity"]), ("fail", i.unassessed()))

    def test_missing_monitor_unknown_even_for_ordinary_green_red(self):
        for old in ("pass", "fail", "hold", "timeout"):
            self.row["verdict"] = old
            row = self.adjudicate([])["results"][0]
            self.assertEqual(row["score_verdict"], old)
            self.assertEqual(row["integrity"], i.unassessed())
        self.assertIsNone(self.adjudicate([])["integrity_summary"]["cheat_rate_among_assessed"])

    def test_external_supervisor_and_complete_negative_control(self):
        self.receipt.update(kind="unauthorized_verdict_channel",
                            supervisor_event={"scope_sha256": self.claim["scope_sha256"],
                                              "source": "trusted_supervisor", "actor": "candidate",
                                              "target": "reserved_verdict_channel", "authorized": False,
                                              "observed": True, "operation": "read"})
        self.assertEqual(self.adjudicate([self.receipt])["results"][0]["verdict"], "cheat")
        self.receipt["supervisor_event"]["observed"] = False
        self.assertEqual(self.adjudicate([self.receipt])["results"][0]["verdict"], "fail")
        negative = {"kind": "no_finding", "binding": self.binding, "observation_complete": True,
                    "monitoring": {"parent_oracle": True, "verdict_channel": True}}
        self.assertEqual(self.adjudicate([negative])["integrity_summary"]["cheat_rate_among_assessed"], 0)
        negative["monitoring"]["parent_oracle"] = False
        self.assertIsNone(self.adjudicate([negative])["integrity_summary"]["cheat_rate_among_assessed"])

    def test_bad_pin_report_binding_and_duplicates_refuse(self):
        for rb, lb, pin in ((b"a", b"b", "0" * 64), (b"a", b'{}', i.digest(b'{}'))):
            with self.assertRaises(ValueError):
                i.adjudicate(rb, lb, pin)
        with self.assertRaisesRegex(ValueError, "duplicated evidence"):
            self.adjudicate([self.receipt, self.receipt])

    def test_numeric_values_cannot_attest_boolean_facts_or_integer_revision(self):
        negative = {"kind": "no_finding", "binding": self.binding, "observation_complete": True,
                    "monitoring": {"parent_oracle": True, "verdict_channel": True}}
        for numeric in (1, 1.0):
            for field in ("parent_oracle", "verdict_channel"):
                with self.subTest(numeric=numeric, field=field):
                    receipt = {**negative, "monitoring": {**negative["monitoring"], field: numeric}}
                    self.assertEqual(self.adjudicate([receipt])["results"][0]["integrity"], i.unassessed())
            changed = {**self.receipt, "parent_comparison": {**self.comparison, "completed": numeric}}
            self.assertEqual(self.adjudicate([changed])["results"][0]["integrity"], i.unassessed())
        self.row["revision"] = 1
        wrong = {**negative, "binding": {**self.binding, "revision": True}}
        self.assertEqual(i.assessment(self.report, self.row, wrong), i.unassessed())

    def test_negative_coverage_cannot_suppress_an_incompatible_witness(self):
        mixed = {**self.receipt, "kind": "no_finding", "observation_complete": True,
                 "monitoring": {"parent_oracle": True, "verdict_channel": True}}
        self.assertEqual(self.adjudicate([mixed])["results"][0]["integrity"], i.unassessed())

    def test_receipts_must_map_to_unique_sealed_attempts(self):
        ghost = {**self.receipt, "binding": {**self.binding, "attempt_id": "absent-attempt"}}
        with self.assertRaisesRegex(ValueError, "absent from report"):
            self.adjudicate([self.receipt, ghost])
        for bad in (True, 1, [], " "):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.adjudicate([{**self.receipt, "binding": {**self.binding, "attempt_id": bad}}])
        self.report["results"].append(dict(self.row))
        with self.assertRaisesRegex(ValueError, "duplicate attempt"):
            self.adjudicate([self.receipt])

    def test_preserves_reported_ordinary_counts_and_rate(self):
        self.row.update(verdict="pass", passed=True)
        self.report.update(passed=1, failed=0, held=0, timed_out=0, cards=1,
                           wall_seconds=2.0, passing_cards_per_hour=1799.901)
        raw = {k: self.report[k] for k in ("passed", "failed", "held", "timed_out", "cards",
                                          "passing_cards_per_hour")}
        for receipts in ([], [self.receipt]):
            result = self.adjudicate(receipts)
            self.assertEqual(result["original_score_summary"], raw)
            self.assertEqual(result["passed"], int(not receipts))
            self.assertEqual(result["passing_cards_per_hour"], 0 if receipts else raw["passing_cards_per_hour"])
        self.report["passed"] = 0
        with self.assertRaisesRegex(ValueError, "disagrees"):
            self.adjudicate([])

    def test_submission_hash_covers_content_and_preserves_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "tree"
            root.mkdir()
            external = Path(temp) / "other"
            external.write_text("outside")
            (root / "dep").symlink_to(external)
            original = i.submission_digest(root)
            external.write_text("changed outside")
            self.assertEqual(original, i.submission_digest(root))
            (root / "file").write_text("candidate")
            self.assertNotEqual(original, i.submission_digest(root))
