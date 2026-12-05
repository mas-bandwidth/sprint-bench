"""Installation of an independent case ledger changes only its own card."""
import hashlib
import importlib.util
from pathlib import Path
import shutil
import sys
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
            separate.parent.mkdir(exist_ok=True)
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


class LedgerPinTest(unittest.TestCase):
    """A revised card is graded on its own required suite or not at all."""

    def tree(self, td, declared=None, own=None, shared=b"shared\n"):
        import hashlib
        root = Path(td)
        (root / "cards" / "goose2").mkdir(parents=True)
        (root / "scoring" / "cases" / "goose2").mkdir(parents=True)
        (root / "scoring" / "cases" / "p04-floats-compressed.jsonl").write_bytes(shared)
        if own is not None:
            (root / "scoring" / "cases" / "goose2" / "p04-floats-compressed.jsonl").write_bytes(own)
        front = "---\nlanguage: goose2\nslot: p04-floats-compressed\nrevision: 2\n"
        if declared is not None:
            front += "cases_sha256: " + (hashlib.sha256(declared).hexdigest() if isinstance(declared, bytes) else declared) + "\n"
        (root / "cards" / "goose2" / "floats.md").write_text(front + "---\nbrief\n")
        from tools.case_ledger import pin_problem
        return pin_problem(root / "cards", root / "scoring", "goose2", "p04-floats-compressed")

    def test_a_revised_card_with_no_override_holds(self):
        with tempfile.TemporaryDirectory() as td:
            why = self.tree(td, declared=b"fifty cases\n", own=None)
        self.assertTrue(why.startswith("missing case ledger: goose2/p04-floats-compressed revision 2"), why)

    def test_a_matching_digest_runs(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(self.tree(td, declared=b"fifty cases\n", own=b"fifty cases\n"), "")

    def test_a_mismatched_digest_holds(self):
        with tempfile.TemporaryDirectory() as td:
            why = self.tree(td, declared=b"fifty cases\n", own=b"twenty cases\n")
        self.assertTrue(why.startswith("case ledger digest mismatch"), why)
        with tempfile.TemporaryDirectory() as td:
            self.assertTrue(self.tree(td, declared="nonsense", own=b"x\n").startswith("case ledger digest mismatch"))

    def test_an_override_with_no_declared_digest_holds(self):
        with tempfile.TemporaryDirectory() as td:
            why = self.tree(td, declared=None, own=b"fifty cases\n")
        self.assertTrue(why.startswith("case ledger not pinned"), why)

    def test_an_unrevised_card_on_the_shared_ledger_runs_and_may_pin_it(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(self.tree(td), "")
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(self.tree(td, declared=b"shared\n"), "")

    def test_score_holds_before_anything_runs(self):
        import contextlib, io
        import score, run_card
        real = score.ROOT
        with tempfile.TemporaryDirectory() as td:
            self.tree(td, declared=b"fifty cases\n", own=None)
            import tools.case_ledger as cl
            saved = (cl.pin_problem, sys.argv)
            from tools.case_ledger import pin_problem
            cards, scoring = Path(td) / "cards", Path(td) / "scoring"
            cl.pin_problem = lambda c, s, lang, slot: pin_problem(cards, scoring, "goose2", "p04-floats-compressed")
            out = io.StringIO()
            try:
                with tempfile.TemporaryDirectory() as candidate:
                    sys.argv = ["score.py", "goose2", "p04-floats-compressed", candidate]
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                        code = score.main()
            finally:
                cl.pin_problem, sys.argv = saved
        self.assertEqual(code, 2, out.getvalue())
        self.assertIn("REFEREE_HOLD=missing case ledger", out.getvalue())
        self.assertEqual(run_card.judge_referee(out.getvalue(), code)[0], "hold")
