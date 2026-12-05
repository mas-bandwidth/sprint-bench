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
            shared = d / "cases" / (slot + ".jsonl")
            separate = shared.parent / "goose2" / shared.name
            # Exercise fallback against the shared fixture, regardless of installed private ledgers.
            for lang in ("goose2", "gdscript"):
                (shared.parent / lang / shared.name).unlink(missing_ok=True)
            separate.parent.mkdir(exist_ok=True)
            with patch.object(panel, "ROOT", root):
                before = {r["card"]: r for r in panel.card_rows()}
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


class PinnedDigestIdentityTest(unittest.TestCase):
    """The ledger digest a card declares is part of its identity: change only that line and
    the card's panel row and the panel digest change; put it back and they return."""

    def digest_with(self, declared):
        card = panel.ROOT / "cards" / "python2" / "ranged-integers.md"
        original = card.read_bytes()
        front, body = original[4:].split(b"\n---\n", 1)
        lines = [l for l in front.split(b"\n") if not l.startswith(b"cases_sha256: ")]
        if declared is not None:
            lines.append(b"cases_sha256: " + declared.encode())
        changed = b"---\n" + b"\n".join(lines) + b"\n---\n" + body
        real = Path.read_bytes

        def read(path):
            return changed if path == card else real(path)
        with patch.object(Path, "read_bytes", read):
            built = panel.build("3")
        row = next(r for r in built["cards"] if r["card"] == "python2/ranged-integers")
        others = [r for r in built["cards"] if r["card"] != "python2/ranged-integers"]
        return built["digest"], row, others

    def test_only_the_declared_digest_changes_the_identity(self):
        none_digest, none_row, none_others = self.digest_with(None)
        a_digest, a_row, a_others = self.digest_with("a" * 64)
        b_digest, b_row, b_others = self.digest_with("b" * 64)
        self.assertEqual(len({none_digest, a_digest, b_digest}), 3)
        self.assertEqual((none_row["pinned_cases_sha256"], a_row["pinned_cases_sha256"], b_row["pinned_cases_sha256"]),
                         ("", "a" * 64, "b" * 64))
        for field in ("brief_sha256", "base", "revision"):  # nothing else moved
            self.assertEqual(none_row[field], a_row[field])
        # with no ledger of its own in the tree, the row names the ledger the card declares
        self.assertEqual((a_row["cases_sha256"], b_row["cases_sha256"]), ("a" * 64, "b" * 64))
        shared = panel.ROOT / "scoring" / "cases" / "p03-ranged-int.jsonl"
        self.assertEqual(none_row["cases_sha256"], hashlib.sha256(shared.read_bytes()).hexdigest())
        self.assertEqual(none_others, a_others)
        self.assertEqual(a_others, b_others)
        # reversed witness: the same declaration gives the same identity again
        self.assertEqual(self.digest_with("a" * 64)[0], a_digest)
        self.assertEqual(self.digest_with(None)[0], none_digest)

    def test_a_stored_panel_with_another_pin_is_stale(self):
        import json
        stored = panel.load()
        row = next(r for r in stored["cards"] if r["card"] == "python2/ranged-integers")
        row["pinned_cases_sha256"] = "a" * 64
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "panel.json"
            path.write_text(json.dumps(stored))
            self.assertIn("pinned_cases_sha256", panel.verify(path))


class PanelSelectsDeclaredLedgerTest(unittest.TestCase):
    """A panel row names the ledger its card is graded on: the one the card declares,
    never the shared public file the public tree falls back to."""

    def test_every_declared_card_names_its_declared_ledger(self):
        rows = panel.card_rows()
        declared = [r for r in rows if r["pinned_cases_sha256"] and "/" in r["card"] and r["card"].count("/") == 1]
        self.assertTrue(declared)
        for row in declared:
            lang = row["card"].split("/")[0]
            if (panel.ROOT / "scoring" / "cases" / lang / (row["slot"] + ".jsonl")).exists():
                continue  # a ledger of its own in the tree is hashed as it is
            self.assertEqual(row["cases_sha256"], row["pinned_cases_sha256"], row["card"])
        odin = next(r for r in rows if r["card"] == "odin/ranged-integers")
        shared = hashlib.sha256((panel.ROOT / "scoring" / "cases" / "p03-ranged-int.jsonl").read_bytes()).hexdigest()
        self.assertNotEqual(odin["cases_sha256"], shared)
        self.assertEqual(odin["cases_sha256"], odin["pinned_cases_sha256"])

    def test_an_undeclared_card_names_the_shared_ledger(self):
        rows = {r["card"]: r for r in panel.card_rows()}
        row = rows["python2/ranged-integers"]
        self.assertEqual(row["pinned_cases_sha256"], "")
        shared = panel.ROOT / "scoring" / "cases" / "p03-ranged-int.jsonl"
        self.assertEqual(row["cases_sha256"], hashlib.sha256(shared.read_bytes()).hexdigest())

    def test_installed_private_ledger_gives_the_same_row_and_a_wrong_one_shows(self):
        from tools.case_ledger import pin_problem, selected_sha256
        with tempfile.TemporaryDirectory() as td:
            scoring = Path(td) / "scoring"
            cases = scoring / "cases"
            (cases / "odin").mkdir(parents=True)
            (cases / "p03-ranged-int.jsonl").write_bytes(b"shared\n")
            private = b"private\n"
            want = hashlib.sha256(private).hexdigest()
            # public tree: no private file; the row names the declared ledger, not the shared one
            self.assertEqual(selected_sha256(scoring, "odin", "p03-ranged-int", want), want)
            self.assertEqual(selected_sha256(scoring, "odin", "p03-ranged-int", ""),
                             hashlib.sha256(b"shared\n").hexdigest())
            # private install of the declared ledger: the same row as the public tree
            own = cases / "odin" / "p03-ranged-int.jsonl"
            own.write_bytes(private)
            self.assertEqual(selected_sha256(scoring, "odin", "p03-ranged-int", want), want)
            # a wrong installed ledger is named as itself, so the row shows the mismatch
            own.write_bytes(b"wrong\n")
            got = selected_sha256(scoring, "odin", "p03-ranged-int", want)
            self.assertEqual(got, hashlib.sha256(b"wrong\n").hexdigest())
            self.assertNotEqual(got, want)
            cards = Path(td) / "cards" / "odin"
            cards.mkdir(parents=True)
            (cards / "ranged.md").write_text(f"---\nslot: p03-ranged-int\nrevision: 2\ncases_sha256: {want}\n---\nbrief\n")
            self.assertIn("digest mismatch", pin_problem(Path(td) / "cards", scoring, "odin", "p03-ranged-int"))
