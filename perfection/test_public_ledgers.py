"""Every allowlisted public ledger is an original public release blob, first published at the commit it names.

perfection/public-ledgers.sha256 pairs each entry with a '# origin <commit> <path>' line. This reads that
commit's blob from the local Git object store (no network, no clock) and requires: the blob's SHA-256 is the
listed digest, the file in this tree has those bytes, and no earlier commit held that path. A full checkout
(fetch-depth 0) is needed; a commit that is not present fails, never skips.
Run: python3 -m unittest perfection/test_public_ledgers.py
"""
import hashlib
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWLIST = ROOT / "perfection" / "public-ledgers.sha256"


def git(*args) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def entries() -> list[tuple[str, str, str]]:
    out, origin = [], None
    for line in ALLOWLIST.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"# origin ([0-9a-f]{40}) (\S+)", line)
        if m:
            origin = m.groups()
        elif line.strip() and not line.startswith("#"):
            digest, path = line.split("  ", 1)
            assert origin and origin[1] == path, f"{path}: no '# origin <commit> {path}' line above it"
            out.append((digest, path, origin[0]))
            origin = None
    return out


class PublicLedgerProvenance(unittest.TestCase):
    def test_every_entry_is_the_blob_its_origin_commit_published(self):
        listed = entries()
        self.assertTrue(listed)
        for digest, path, commit in listed:
            with self.subTest(path=path):
                blob = git("cat-file", "blob", f"{commit}:{path}")
                self.assertEqual(hashlib.sha256(blob).hexdigest(), digest, "listed digest is not the origin blob")
                self.assertEqual((ROOT / path).read_bytes(), blob, "the tree's file is not the origin blob")
                parents = git("rev-list", "--parents", "-n", "1", commit).split()[1:]
                for parent in parents:  # first published there: no parent held this path
                    held = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{parent.decode()}:{path}"],
                                          capture_output=True).returncode == 0
                    self.assertFalse(held, f"{path} already existed before {commit}")

    def test_every_tracked_ledger_is_listed(self):
        tracked = {p for p in git("ls-files", "scoring/cases").decode().splitlines() if p.endswith(".jsonl")}
        self.assertEqual(tracked, {path for _, path, _ in entries()})


if __name__ == "__main__":
    unittest.main()
