"""Tests for the native trial recipes. Run: python3 -m unittest discover scoring."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "tools"))
import trial_native

SLOT = "t07-table-fixed-counted-arrays"


class ZigT07Recipe(unittest.TestCase):
    def test_build_carries_every_adapter_source(self):
        build, launch = trial_native.recipe("zig", SLOT, HERE)
        adapter = HERE / "zig" / "t07"
        self.assertEqual(build[2], (adapter / "build.sh").read_text(encoding="utf-8"))
        self.assertIn('@import("slot_t07-table-fixed-counted-arrays.zig").run()', build[4])
        for i, name in enumerate(("emit.go.txt", "Depot.schema", "describe.zig", "launch.py")):
            self.assertEqual(build[5 + i], (adapter / name).read_text(encoding="utf-8"))
        self.assertIn("launch.py", launch[-1])

    def test_other_zig_slots_keep_the_plain_driver(self):
        build, launch = trial_native.recipe("zig", "t01-table-scalars", HERE)
        self.assertEqual(build[3], "native-build")
        self.assertIn("./.trial-native/driver", launch[-1])

    def test_launcher_refuses_a_name_that_is_not_an_identifier(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = Path(tmp) / "request.json"
            request.write_text(json.dumps({"op": "describe", "params": {"unit": "t07pilot"},
                                           "input": {"table": "../x", "field": "items"}}))
            env = dict(os.environ, SPRINT_BENCH_REQUEST=str(request))
            done = subprocess.run([sys.executable, "-I", str(HERE / "zig" / "t07" / "launch.py")],
                                  env=env, capture_output=True)
            self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()
