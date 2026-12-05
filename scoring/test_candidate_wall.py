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


class SyntheticIdentityTests(unittest.TestCase):
    """The wall's /etc/passwd and /etc/group: invented, naming only its own uid and gid."""

    def test_entries_for_the_current_ids_only(self):
        passwd, group = wall.identity(1001, 1002)
        self.assertEqual(passwd, "root:x:0:0:root:/root:/usr/sbin/nologin\n"
                                 "bench:x:1001:1002:bench:/tmp/home:/bin/sh\n")
        self.assertEqual(group, "root:x:0:\nbench:x:1002:\n")

    def test_root_is_not_listed_twice(self):
        self.assertEqual(wall.identity(0, 0), ("root:x:0:0:root:/root:/usr/sbin/nologin\n", "root:x:0:\n"))

    def test_nothing_from_the_host_files(self):
        import getpass
        passwd, group = wall.identity()
        self.assertIn(f":x:{os.getuid()}:{os.getgid()}:", passwd)
        name = getpass.getuser()
        if name not in ("root", "bench"):
            self.assertNotIn(name, passwd + group)
        self.assertEqual(len(passwd.splitlines()), 1 if os.getuid() == 0 else 2)

    def test_fds_hold_the_text(self):
        fds = wall.identity_fds(5, 6)
        try:
            got = []
            for fd in fds:
                with os.fdopen(os.dup(fd), "rb") as f:
                    got.append(f.read().decode())
        finally:
            for fd in fds:
                os.close(fd)
        self.assertEqual(tuple(got), wall.identity(5, 6))

    def test_command_binds_the_data_and_nothing_of_the_host_etc(self):
        with tempfile.TemporaryDirectory() as td, \
                patch.object(wall.sys, "platform", "linux"), \
                patch.object(wall.Path, "is_file", lambda self: True):
            cmd = wall.command(["dotnet", "build"], Path(td), {"PATH": "/usr/bin"}, identity_files=(41, 42))
        i = cmd.index("--")
        setup = cmd[:i]
        self.assertIn("--ro-bind-data 41 /etc/passwd --ro-bind-data 42 /etc/group", " ".join(setup))
        for n, arg in enumerate(setup):
            if arg in ("--ro-bind", "--bind"):
                self.assertNotIn(setup[n + 1], ("/etc", "/etc/passwd", "/etc/group"))

    def test_dotnet_first_use_mutex_directory_exists_before_any_process(self):
        # Concurrent first-use dotnet processes in one wall raced creating the shared-memory
        # mutex directory's parents (NuGet-Migrations, mkdirat ENOENT). The wall now makes it.
        mutex = "/tmp/home/.dotnet/corefx/Runtime/SharedMemory/.dotnet/shm/session1"
        with tempfile.TemporaryDirectory() as td, \
                patch.object(wall.sys, "platform", "linux"), \
                patch.object(wall.Path, "is_file", lambda self: True):
            with_dotnet = wall.command(["dotnet", "build"], Path(td), {"PATH": "/usr/bin", "DOTNET_ROOT": "/usr/lib/dotnet"})
            without = wall.command(["/bin/true"], Path(td), {"PATH": "/usr/bin"})
        setup = with_dotnet[:with_dotnet.index("--")]
        n = setup.index(mutex)
        self.assertEqual(setup[n - 1], "--dir")
        # after the fresh /tmp and its home, so the tmpfs does not cover it
        self.assertGreater(n, setup.index("/tmp/home"))
        self.assertGreater(setup.index("/tmp/home"), setup.index("--tmpfs"))
        self.assertNotIn(mutex, without)

    def test_run_passes_the_fds_and_closes_them(self):
        seen = {}

        def popen(cmd, **kw):
            seen["pass_fds"] = kw["pass_fds"]
            seen["cmd"] = cmd
            for fd in kw["pass_fds"]:
                os.fstat(fd)  # open while the child starts
            raise OSError("stop here")

        with tempfile.TemporaryDirectory() as td, \
                patch.object(wall.sys, "platform", "linux"), \
                patch.object(wall.Path, "is_file", lambda self: True), \
                patch.object(wall.subprocess, "Popen", popen):
            with self.assertRaises(wall.WallError):
                wall.run(["/bin/true"], Path(td), {}, None)
        passwd_fd, group_fd = seen["pass_fds"]
        joined = " ".join(seen["cmd"])
        self.assertIn(f"--ro-bind-data {passwd_fd} /etc/passwd", joined)
        self.assertIn(f"--ro-bind-data {group_fd} /etc/group", joined)
        for fd in (passwd_fd, group_fd):
            with self.assertRaises(OSError):
                os.fstat(fd)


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

    def test_current_user_resolves_to_the_synthetic_entry(self):
        code = """
import grp, json, os, pwd
u = pwd.getpwuid(os.getuid()); g = grp.getgrgid(os.getgid())
print(json.dumps([u.pw_name, u.pw_dir, g.gr_name, open("/etc/passwd").read() == open("/etc/passwd").read()]))
"""
        result = self.run_code(code)
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = "root" if os.getuid() == 0 else "bench"
        self.assertEqual(json.loads(result.stdout)[:3],
                         [expected, "/root" if os.getuid() == 0 else "/tmp/home",
                          "root" if os.getgid() == 0 else "bench"])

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
