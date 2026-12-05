"""The public tree guard refuses private scoring material: red when it is planted, green on this tree."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import public_tree_guard as guard  # noqa: E402

# A sample private ledger row: a scored case with its expected reply (synthetic values).
ROW = {"canary": "sprint-cards-00000000-0000-0000-0000-000000000000", "slot": "t07-table-fixed-counted-arrays",
       "case": "hidden-0001", "request": {"v": 1, "slot": "t07-table-fixed-counted-arrays", "op": "decode",
                                          "params": {}, "input": {"bytes": "00"}},
       "expected": {"ok": False, "reason": "wire"}, "score_ready": True}
PUBLIC = b'{"case": "public-0", "request": {"op": "decode"}, "expected": {"ok": true}}\n'


class PublicTreeGuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        # no private host list from this machine: each test names the list it means
        patch = mock.patch.object(guard, "private_hosts", lambda environ=None: [])
        patch.start()
        self.addCleanup(patch.stop)
        self.put("scoring/cases/p01-const-enum-flags.jsonl", PUBLIC)
        self.put(guard.ALLOWLIST, f"{hashlib.sha256(PUBLIC).hexdigest()}  scoring/cases/p01-const-enum-flags.jsonl\n")
        self.put("scoring/test_example.py", 'self.assertEqual(got["expected"], 1)\n')

    def put(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode() if isinstance(data, str) else data)

    def test_a_clean_tree_passes(self):
        self.assertEqual(guard.problems(self.root), [])

    def test_a_planted_private_ledger_is_refused(self):
        self.put("scoring/cases/zig/t07-table-fixed-counted-arrays.jsonl", json.dumps(ROW) + "\n")
        found = guard.problems(self.root)
        self.assertEqual(len(found), 1)
        self.assertIn("scoring/cases/zig/t07-table-fixed-counted-arrays.jsonl", found[0])

    def test_rows_hidden_elsewhere_are_refused(self):
        for rel, data in (("perfection/changes/notes.md", "context\n" + json.dumps(ROW) + "\n"),
                          ("fix/ledger.json", json.dumps({"rows": [ROW]}, indent=2)),
                          ("cards/zig/x.jsonl", json.dumps(ROW) + ",\n")):
            with self.subTest(rel=rel):
                self.put(rel, data)
                self.assertTrue(any(rel in line for line in guard.problems(self.root)))
                (self.root / rel).unlink()

    def test_a_declared_ledger_with_other_bytes_is_refused(self):
        self.put("scoring/cases/p01-const-enum-flags.jsonl", PUBLIC + json.dumps(ROW).encode() + b"\n")
        self.assertIn("is not the one in", "\n".join(guard.problems(self.root)))

    def test_archives_are_refused(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            info = tarfile.TarInfo("ledger.jsonl")
            body = json.dumps(ROW).encode()
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
        self.put("private-ledgers.tgz", gzip.compress(buf.getvalue()))
        self.put("innocent.bin", gzip.compress(b"x"))
        self.put("plain.tar", buf.getvalue())
        found = "\n".join(guard.problems(self.root))
        for rel in ("private-ledgers.tgz", "innocent.bin", "plain.tar"):
            self.assertIn(rel + ": an archive", found)

    def test_receipts_with_raw_output_or_a_host_name_are_refused(self):
        safe = {"receipt": "mutant-red", "card": "c2/packet-arrays", "host": "linux-x86_64",
                "verdict": {"verdict": "fail", "gate": "pass", "referee": "red"}, "case_ids": ["case-0001"]}
        self.put("perfection/receipts/c2/packet-arrays/mutant-red.json", json.dumps(safe))
        self.assertEqual(guard.problems(self.root), [])
        for bad in ({"host": "bench-a.example.org"},
                    {"named_case": {"case": "case-0001", "detail": "mismatch: expected {} got {}"}},
                    {"stderr_tail": "x"}):
            with self.subTest(bad=bad):
                self.put("perfection/receipts/c2/packet-arrays/mutant-red.json", json.dumps(dict(safe, **bad)))
                self.assertEqual(len(guard.problems(self.root)), 1)

    def test_this_tree_is_clean(self):
        self.assertEqual(guard.problems(HERE.parent, hosts=[]), [])

    # Planted names are built from parts so this file itself holds none of them whole.
    def test_generic_host_names_and_home_paths_are_refused_without_a_list(self):
        planted = {"docs/a.md": "ssh " + "box7" + ".local" + " to run it\n",
                   "docs/b.md": "reach " + "runner" + ".tail" + "0abc12.ts" + ".net" + "\n",
                   "docs/c.tsv": "x\tthe tailnet is " + "tail" + "9f3e21" + "\n",
                   "docs/d.sh": "cd " + "/home" + "/someone/perfect-100\n",
                   "docs/e.txt": "wrote " + "/Users" + "/someone/tmp/out\n"}
        for rel, text in planted.items():
            with self.subTest(rel=rel):
                self.put(rel, text)
                found = guard.problems(self.root, hosts=[])
                self.assertEqual(len(found), 1, found)
                self.assertIn(rel + ":1: a machine name or home directory", found[0])
                (self.root / rel).unlink()
        for fine in ('Path.home() / ".local/share/x"', '"$J/home/go/pkg/mod"', "~/.local/bin", "linux-x86_64 bench-a",
                     "$HOME/sdk", "localhost", "tailor-made"):
            with self.subTest(fine=fine):
                self.put("docs/fine.txt", fine + "\n")
                self.assertEqual(guard.problems(self.root, hosts=[]), [])

    def test_names_on_the_private_list_are_refused(self):
        hosts = ["box-" + "seven", "orchid" + "lab"]
        for text in ("ran on box-" + "seven today", "arm BOX" + "SEVEN-dsflash", "(Orchid" + "Lab, darwin-arm64)"):
            with self.subTest(text=text):
                self.put("VOID.tsv", "card\t" + text + "\n")
                self.assertEqual(len(guard.problems(self.root, hosts=hosts)), 1)
                self.assertEqual(guard.problems(self.root, hosts=[]), [], "the name is only known from the list")
        self.put("VOID.tsv", "card\tbox-sevenfold orchidlabs\n")  # whole words only
        self.assertEqual(guard.problems(self.root, hosts=hosts), [])

    def test_the_private_list_is_read_from_this_machine_only(self):
        self.addCleanup(mock.patch.stopall)
        mock.patch.stopall()  # the real reader, against a planted environment
        listed = self.root.parent / (self.root.name + "-hosts")
        listed.write_text("# fleet\nbox-" + "seven  # bench\n\n")
        self.addCleanup(listed.unlink)
        self.assertEqual(guard.private_hosts({"SPRINT_BENCH_PRIVATE_HOSTS": str(listed)}), ["box-" + "seven"])
        self.assertEqual(guard.private_hosts({"HOME": str(self.root / "nobody")}), [])
        with self.assertRaises(SystemExit):
            guard.private_hosts({"SPRINT_BENCH_PRIVATE_HOSTS": str(self.root / "absent")})


if __name__ == "__main__":
    unittest.main()
