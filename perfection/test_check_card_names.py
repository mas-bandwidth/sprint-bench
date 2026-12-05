"""check.py build and check handle every card-name shape: language/stem, port/<family>/<language>/<stem>, bare stem.

No real time, no network, no scorer: the evidence is synthetic and load_evidence is replaced.
Run: python3 -m unittest perfection/test_check_card_names.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check  # noqa: E402

CARDS = {"c2/packet-arrays": "t03-packet-arrays",
         "port/fixed/go2/atan2": "port-fixed-atan2",
         "python-nexus-server-decide": "policy-decide"}


def evidence(root: Path) -> dict:
    rows = {card: {"card": card, "slot": slot, "base": "b" * 40, "revision": 1, "brief_sha256": "1" * 64,
                   "cases_sha256": "2" * 64, "pinned_cases_sha256": "2" * 64} for card, slot in CARDS.items()}
    return {"root": root, "scoring": "3" * 64, "rows": rows, "served": {}, "runs": [], "panel": "4" * 64,
            "external": {}, "verdicts": [], "held": [], "ranks": {}, "selection": {}}


class CardNameShapes(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        (self.root / "perfection").mkdir()
        patch = mock.patch.object(check, "load_evidence", lambda root=None: evidence(self.root))
        patch.start()
        self.addCleanup(patch.stop)

    def test_build_then_check_is_clean_for_every_shape(self):
        records = check.build(self.root)
        self.assertEqual(sorted(r["card"] for r in records), sorted(CARDS))
        for rel in ("c2/packet-arrays.json", "port/fixed/go2/atan2.json", "python-nexus-server-decide.json"):
            self.assertTrue((self.root / "perfection" / "records" / rel).is_file(), rel)
        self.assertEqual(check.check(self.root), [])

    def test_a_port_card_reads_its_receipts_from_its_own_directory(self):
        d = self.root / "perfection" / "receipts" / "port" / "fixed" / "go2" / "atan2"
        d.mkdir(parents=True)
        (d / "base-red.json").write_text(json.dumps({"receipt": "base-red"}))
        got = check.receipts(evidence(self.root), "port/fixed/go2/atan2")
        self.assertIsNotNone(got["base-red"])
        self.assertEqual(check.pointer("port/fixed/go2/atan2", "base-red"),
                         "perfection/receipts/port/fixed/go2/atan2/base-red.json")

    def test_language_of_each_shape(self):
        self.assertEqual(check.card_language("c2/packet-arrays"), "c2")
        self.assertEqual(check.card_language("port/fixed/go2/atan2"), "go2")
        self.assertEqual(check.card_language("python-nexus-server-decide"), "")

    def test_a_name_that_climbs_out_is_refused(self):
        for bad in ("../x", "c2/../../x", "", "c2//x"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check.record_path(self.root, bad)


if __name__ == "__main__":
    unittest.main()
