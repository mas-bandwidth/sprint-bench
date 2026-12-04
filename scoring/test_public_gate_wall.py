import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
import run_card

META = {"language": "zig", "slot": "f01-fixed-form-core",
        "done_when": 'go test -run "^TestSlot_Example(|NegativeControl)$"'}
GATE = b"--- PASS: TestSlot_Example (0s)\n--- PASS: TestSlot_ExampleNegativeControl (0s)\n"


class PublicGateWall(unittest.TestCase):
    def test_changes_in_public_gate_copy_do_not_reach_private_referee(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source"
            source.mkdir()
            (source / "witness").write_text("original")
            (source / "witness").chmod(0o644)
            executed = []

            def gate(argv, cwd, env, timeout, protected):
                self.assertEqual(argv, ["/bin/sh", "-c", META["done_when"]])
                self.assertIn(source.resolve(), protected)
                self.assertNotEqual(cwd.resolve(), source.resolve())
                (cwd / "witness").write_text("public gate marker")
                return subprocess.CompletedProcess(argv, 0, GATE, b"")

            def referee(argv, **kwargs):
                self.assertEqual(Path(argv[2]), run_card.ROOT / "scoring/score.py")
                self.assertEqual((Path(argv[-1]) / "witness").read_text(), "original")
                self.assertEqual(kwargs["cwd"], run_card.ROOT)
                executed.append(run_card.integrity.submission_digest(Path(argv[-1])))
                return subprocess.CompletedProcess(argv, 0, "REFEREE_VERDICT=green\n", "")

            with patch.object(run_card.toolchains, "hold_reason", return_value=""), \
                 patch.object(run_card, "toolchain_env", return_value={}), \
                 patch.object(run_card.candidate_wall, "run", side_effect=gate), \
                 patch.object(run_card.subprocess, "run", side_effect=referee):
                row = run_card.score_candidate(META, source)
                self.assertEqual(row["verdict"], "pass")
                self.assertEqual(executed, [row["submission_sha256"]])
                self.assertNotEqual(row["submission_sha256"], run_card.integrity.submission_digest(source))
            self.assertEqual((source / "witness").read_text(), "original")

    def test_gate_wall_failure_is_a_hold_before_any_referee(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(run_card.toolchains, "hold_reason", return_value=""), \
             patch.object(run_card, "toolchain_env", return_value={}), \
             patch.object(run_card.candidate_wall, "run", side_effect=run_card.candidate_wall.WallError("offline")), \
             patch.object(run_card.subprocess, "run") as child:
            result = run_card.score_candidate(META, Path(td))
            self.assertEqual((result["verdict"], result["gate"], result["referee"]), ("hold", "hold", "not-run"))
            self.assertIn("isolation", result["cause"])
            child.assert_not_called()

    def test_snapshot_refuses_nonregular_and_linked_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            marker = root / "control"
            marker.write_text("unchanged")
            for name, make in (("reference", lambda p: p.symlink_to(marker)),
                               ("hard-link", lambda p: os.link(marker, p)),
                               ("pipe", os.mkfifo)):
                with self.subTest(name=name):
                    source = root / name
                    source.mkdir()
                    make(source / "entry")
                    dest = root / "snapshot"
                    with self.assertRaisesRegex(ValueError, "plain files"):
                        run_card.copy_submission(source, dest)
                    self.assertFalse(dest.exists())
                    self.assertEqual(marker.read_text(), "unchanged")

    def test_overlay_holds_on_a_linked_destination(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            marker = root / "control"
            marker.write_text("unchanged")
            src, dst = root/"input", root/"output"
            src.mkdir(); dst.mkdir()
            (src/"entry").write_text("new")
            (dst/"entry").symlink_to(marker)
            with self.assertRaisesRegex(ValueError, "regular file"):
                run_card.overlay(src, dst)
            self.assertEqual(marker.read_text(), "unchanged")


if __name__ == "__main__":
    unittest.main()
