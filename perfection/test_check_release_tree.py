"""Exercise the release gate against real local Git objects and a privately approved receipt."""
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

import check_release_tree as release
import prove


class ReleaseTreeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "release"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.legacy = self.repo / "perfection/receipts/legacy.txt"
        self.legacy.parent.mkdir(parents=True)
        self.legacy.write_text("legacy fixture\n")
        self.git("add", ".")
        self.git("commit", "-qm", "basis")
        self.basis = self.git("rev-parse", "HEAD")

        public = self.tmp / "writer"
        p = prove.Prover(prove.ROOT, public, private_out=self.tmp / "archive")
        card = prove.load_card(prove.ROOT, "python2/ranged-integers")
        name = "reference-green"
        raw = p.receipt(card, name, "a" * 64, {}, {"verdict": {"verdict": "pass", "gate": "pass",
                        "referee": "green"}}, "synthetic", {"meets_bar": True})
        p.write(card, name, raw)
        relative = p.path(card, name).relative_to(public)
        data = (public / relative).read_bytes()
        approved = p.check_public(card, name)
        self.assertEqual(approved, hashlib.sha256(data).hexdigest())
        self.manifest = self.tmp / "approved"
        self.manifest.write_text(f"{approved}  {relative.as_posix()}\n")
        self.path = self.legacy.parent / relative
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(data)
        self.git("add", ".")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.repo, *args]).decode().strip()

    def verify(self, candidate=None):
        return release.verify(self.repo, self.basis, candidate or self.git("write-tree"), self.manifest)

    def test_tree_and_direct_commit_use_immutable_objects(self):
        (self.repo / "perfection/other.txt").write_text("separately reviewed")
        self.git("add", ".")
        tree = self.git("write-tree")
        self.git("commit", "-qm", "release")
        commit = self.git("rev-parse", "HEAD")
        self.path.write_text("different working file")
        self.assertEqual(self.verify(tree), tree)
        self.assertEqual(self.verify(commit), tree)
        self.git("commit", "--allow-empty", "-qm", "intermediate parent")
        with self.assertRaisesRegex(ValueError, "parent"):
            self.verify(self.git("rev-parse", "HEAD"))
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.verify("HEAD")

    def test_reformatted_blob(self):
        self.path.write_bytes(b" " + self.path.read_bytes())
        self.git("add", ".")
        with self.assertRaisesRegex(ValueError, "approved bytes"):
            self.verify()

    def test_unapproved_extra_or_changed_legacy_file(self):
        extra = self.legacy.with_name("notes.txt")
        extra.write_text("unselected")
        self.git("add", ".")
        with self.assertRaisesRegex(ValueError, "paths"):
            self.verify()
        extra.unlink()
        self.legacy.write_text("changed")
        self.git("add", "-A")
        with self.assertRaisesRegex(ValueError, "paths"):
            self.verify()
        self.legacy.unlink()
        self.git("add", "-A")
        with self.assertRaisesRegex(ValueError, "deletion"):
            self.verify()

    def test_executable_and_symlink_modes(self):
        self.git("update-index", "--chmod=+x", str(self.path.relative_to(self.repo)))
        with self.assertRaisesRegex(ValueError, "mode"):
            self.verify()
        self.path.unlink()
        self.path.symlink_to(self.legacy)
        self.git("add", ".")
        with self.assertRaisesRegex(ValueError, "mode"):
            self.verify()

    def test_invalid_or_repeated_manifest_path(self):
        data = self.manifest.read_bytes()
        for bad in (data + data, data.replace(b"python2/", b"../"), data.replace(b"reference-green", b"other")):
            with self.subTest(bad=bad):
                self.manifest.write_bytes(bad)
                with self.assertRaisesRegex(ValueError, "manifest"):
                    self.verify()


if __name__ == "__main__":
    unittest.main()
