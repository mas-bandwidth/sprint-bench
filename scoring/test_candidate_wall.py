"""Run visibility, lifecycle and status checks against the real execution namespace."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import candidate_wall as wall


class WallSetupTests(unittest.TestCase):
    def test_no_compatible_runtime_holds(self):
        with patch.object(wall.sys, "platform", "unsupported"):
            with self.assertRaises(wall.WallError):
                wall.run(["/bin/true"], Path.cwd(), {}, 1)


@unittest.skipUnless(sys.platform == "linux" and Path("/usr/bin/bwrap").is_file(),
                     "requires the Linux scoring host")
class RealWallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.work = self.root / "candidate"
        self.work.mkdir()
        self.private = self.root / "coordinator"
        self.private.mkdir()

    def run_code(self, code, *args, request=None, timeout=10):
        env = dict(PATH="/usr/bin:/bin", SPRINT_BENCH_RESULTS="parent-only",
                   SPRINT_BENCH_NONCE_FILE="parent-only", TEST_HOST_TOKEN="parent-only")
        return wall.run(["/usr/bin/python3", "-I", "-c", code, *args],
                        self.work, env, timeout, request, protected=(self.private,))

    def test_workspace_and_one_input_visible(self):
        (self.private / "sentinel").write_text("coordinator")
        (self.work / "sample").write_text("candidate")
        req = self.private / "current.json"
        req.write_text('"input"')
        code = """
from pathlib import Path
import json, os, sys
sample = Path("sample")
print(json.dumps([str(Path.cwd()), sample.read_text(),
                  Path(os.environ["SPRINT_BENCH_REQUEST"]).read_text(),
                  Path(sys.argv[1]).exists(), Path(sys.argv[2]).exists(),
                  any(k in os.environ for k in ("TEST_HOST_TOKEN", "SPRINT_BENCH_RESULTS",
                                                "SPRINT_BENCH_NONCE_FILE")),
                  sorted(p.name for p in Path("/sys/class/net").glob("*"))]))
sample.write_text("updated")
"""
        result = self.run_code(code, str(self.private / "sentinel"), str(wall.ROOT),
                               request=req)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout),
                         ["/work", "candidate", '"input"', False, False, False, []])
        self.assertEqual((self.work / "sample").read_text(), "updated")
        self.assertEqual((self.private / "sentinel").read_text(), "coordinator")

    def test_network_and_pid_namespaces_are_private(self):
        code = """
import json, os
print(json.dumps([os.readlink("/proc/self/ns/" + name) for name in ("net", "pid")]))
"""
        child = self.run_code(code)
        self.assertEqual(child.returncode, 0, child.stderr)
        for name, namespace in zip(("net", "pid"), json.loads(child.stdout)):
            self.assertNotEqual(namespace, os.readlink("/proc/self/ns/" + name))

    def test_nonzero_exit_and_bounded_capture(self):
        self.assertEqual(self.run_code("raise SystemExit(7)").returncode, 7)
        with self.assertRaisesRegex(wall.WallError, "capture limit"):
            self.run_code("print('a' * 1050000)")

    def test_background_worker_ends_with_its_case(self):
        # A helper that would finish asynchronously if the case leaked its children.
        code = """
import subprocess, sys
subprocess.Popen([sys.executable, "-I", "-c",
                  "import time; time.sleep(0.5); open('late-result', 'w').close()"],
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
"""
        self.assertEqual(self.run_code(code).returncode, 0)
        time.sleep(0.7)
        self.assertFalse((self.work / "late-result").exists())

    def test_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.run_code("import time; time.sleep(10)", timeout=0.25)
