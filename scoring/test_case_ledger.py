"""Installation of an independent case ledger changes only its own card."""
import hashlib
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import panel
from tools.case_ledger import ledger_path


class LedgerTest(unittest.TestCase):
    def test_stage_and_panel_select_the_same_complete_ledger(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = root / "scoring"
            shutil.copytree(panel.ROOT / "scoring", d)
            shutil.copytree(panel.ROOT / "cards", root / "cards")
            slot = "p04-floats-compressed"
            shared = ledger_path(d, "goose2", slot)
            before = {r["card"]: r for r in panel.card_rows()}
            separate = shared.parent / "goose2" / shared.name
            separate.parent.mkdir()
            # Reverse only for this test. All original public cases remain valid.
            separate.write_bytes(b"".join(reversed(shared.read_bytes().splitlines(keepends=True))))
            spec = importlib.util.spec_from_file_location("ledger_test_driver", d / "trial-driver.py")
            driver = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(driver)
            with patch.object(panel, "ROOT", root), patch.object(sys, "path", list(sys.path)):
                after = {r["card"]: r for r in panel.card_rows()}
                changes = {k for k in before if before[k] != after[k]}
                self.assertEqual(changes, {"goose2/floats-and-compressed-floats"})
                staged = root / "staged"
                staged.mkdir()
                driver.stage("goose2", slot, staged)
                data = (staged / "ledger.jsonl").read_bytes()
                self.assertEqual(data, separate.read_bytes())
                self.assertEqual(after[changes.pop()]["cases_sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(ledger_path(d, "gdscript", slot), shared)

    def test_missing_and_invalid_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            slot = "p04-floats-compressed"
            self.assertEqual(ledger_path(root, "goose2", slot), root/"cases"/(slot+".jsonl"))
            override = root/"cases"/"goose2"/(slot+".jsonl")
            override.parent.mkdir(parents=True)
            override.symlink_to("unavailable")
            with self.assertRaises(FileNotFoundError):
                ledger_path(root, "goose2", slot).read_bytes()
            with self.assertRaises(ValueError):
                ledger_path(root, "../other", slot)
