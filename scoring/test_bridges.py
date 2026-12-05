"""The per-language transports keep the scorer's record contract (findings F5 and F6).

Each test runs the real transport over stand-in drivers written as small shell scripts:
no real time, sockets or network.
"""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import compare_cases as cc  # noqa: E402
import trial_other  # noqa: E402


def outcome(status, out, err=b"", via_bridge=False, expected=None):
    with tempfile.TemporaryDirectory() as td:
        result = Path(td)
        (result / "exit").write_text(f"{status}\n")
        (result / "truncated").write_text("false\n")
        (result / "stdout").write_bytes(out)
        (result / "stderr").write_bytes(err)
        return cc.case_outcome(result, expected or {"ok": False, "reason": "wire"}, via_bridge)


class Native06BridgeTest(unittest.TestCase):
    """scoring/controls/native06/bridge.py (zig and odin strings-and-bytes)."""

    REQUEST = {"v": 1, "slot": "p06-strings-bytes", "op": "decode",
               "params": {"layout": "bytes", "max": "4"}, "input": {"bytes": "0200"}}

    def run_bridge(self, script):
        with tempfile.TemporaryDirectory() as td:
            driver = Path(td) / "driver"
            driver.write_text("#!/bin/sh\n" + script + "\n")
            driver.chmod(stat.S_IRWXU)
            done = subprocess.run([sys.executable, "-I", str(ROOT / "controls/native06/bridge.py"), str(driver)],
                                  input=json.dumps(self.REQUEST).encode(), capture_output=True,
                                  env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")})
        return done.returncode, done.stdout

    def test_one_reply_is_one_record(self):
        self.assertEqual(self.run_bridge("echo ok 8 00"),
                         (0, b'{"ok":true,"value":{"bytes":"00","bits":8}}\n'))
        self.assertEqual(self.run_bridge("echo refuse wire"), (0, b'{"ok":false,"reason":"wire"}\n'))
        self.assertEqual(outcome(*self.run_bridge("echo refuse wire")), ("ok", ""))

    def test_two_records_hold_as_duplicate_result_and_never_crash(self):
        for script in ("echo refuse wire; echo refuse wire", "echo ok 8 00; echo refuse wire"):
            status, out = self.run_bridge(script)
            self.assertEqual(status, 0, script)
            self.assertEqual(cc.record_state(out), cc.DUPLICATE, script)
            self.assertEqual(outcome(status, out), ("hold", cc.DUPLICATE), script)

    def test_no_record_holds_as_missing_output(self):
        for script in ("true", "echo", "echo; echo"):
            self.assertEqual(outcome(*self.run_bridge(script)), ("hold", cc.MISSING), script)

    def test_one_malformed_reply_is_red_malformed(self):
        for script in ("echo nonsense", "echo ok x 00", "echo refuse wire; echo junk", "printf 'ok 8 00\\n\\n'",
                       "printf 'ok 8 \\377\\n'"):
            status, out = self.run_bridge(script)
            self.assertEqual(status, 0, script)
            self.assertEqual(outcome(status, out), ("wrong", "invalid response"), script)

    def test_the_drivers_own_exit_is_kept(self):
        # beside a reply: a completed failure with its status; with no reply: missing output
        self.assertEqual(outcome(*self.run_bridge("echo refuse wire; exit 7")), ("wrong", "exited 7"))
        self.assertEqual(outcome(*self.run_bridge("exit 7")), ("hold", "missing-output (exited 7)"))
        self.assertEqual(outcome(*self.run_bridge("kill -9 $$")), ("hold", "signal 9"))


class Lobster2RunnerTest(unittest.TestCase):
    """The lobster2 bridged runner: compile warnings are dropped from the reply, and the
    runner ends with lobster's own status, never the filter's (finding F6)."""

    WARNING = "driver_p07.lobster(12): warning: unused variable"

    def run_runner(self, script):
        with tempfile.TemporaryDirectory() as td:
            lobster = Path(td) / "lobster"
            lobster.write_text("#!/bin/sh\n" + script + "\n")
            lobster.chmod(stat.S_IRWXU)
            done = subprocess.run(["/bin/sh", "-c", trial_other._LOBSTER2_RUNNER + ' "$@"', "p07", "decode", "x"],
                                  capture_output=True, env={"PATH": f"{td}:/usr/bin:/bin"})
        return done.returncode, done.stdout

    def test_a_reply_after_warnings_is_kept(self):
        self.assertEqual(self.run_runner(f"echo '{self.WARNING}'; echo ok 8 00"), (0, b"ok 8 00\n"))

    def test_only_warnings_is_no_record_not_a_failure(self):
        # before: grep -v exited 1 when it filtered every line, and the bridge read a failed case
        status, out = self.run_runner(f"echo '{self.WARNING}'")
        self.assertEqual(status, 0)
        self.assertEqual(out.strip(), b"")
        status, out = self.run_runner("true")
        self.assertEqual((status, out), (0, b""))

    def test_lobsters_own_status_reaches_the_bridge(self):
        self.assertEqual(self.run_runner("echo ok 8 00; exit 7"), (7, b"ok 8 00\n"))
        self.assertEqual(self.run_runner(f"echo '{self.WARNING}'; exit 3"), (3, b""))
        self.assertEqual(self.run_runner("exit 127")[0], 127)

    def test_through_the_real_bridge(self):
        """Every warning and no reply: the bridge's missing-output (90), held by the scorer."""
        with tempfile.TemporaryDirectory() as td:
            lobster = Path(td) / "lobster"
            lobster.write_text(f"#!/bin/sh\necho '{self.WARNING}'\n")
            lobster.chmod(stat.S_IRWXU)
            request = {"v": 1, "slot": "p07-packet-arrays", "op": "decode",
                       "params": {"element": {"kind": "uint16"}, "count": "1"}, "input": {"bytes": "0100"}}
            done = subprocess.run([sys.executable, "-I", str(ROOT / "tools/line_bridge.py"), "p07-packet-arrays",
                                   "/bin/sh", "-c", trial_other._LOBSTER2_RUNNER + ' "$@"', "p07"],
                                  input=json.dumps(request).encode(), capture_output=True,
                                  env={"PATH": f"{td}:/usr/bin:/bin"})
        self.assertEqual(done.returncode, 90)
        self.assertEqual(outcome(done.returncode, done.stdout, done.stderr, via_bridge=True), ("hold", cc.MISSING))

    def test_warnings_and_two_records_through_the_real_bridge(self):
        """Warnings beside two complete records: the bridge's duplicate-result (91), held, never red."""
        with tempfile.TemporaryDirectory() as td:
            lobster = Path(td) / "lobster"
            lobster.write_text(f"#!/bin/sh\necho '{self.WARNING}'\necho 'ok 16 1'\necho '{self.WARNING}'\n"
                               "echo 'ok 16 1'\n")
            lobster.chmod(stat.S_IRWXU)
            request = {"v": 1, "slot": "p07-packet-arrays", "op": "decode",
                       "params": {"element": {"kind": "uint16"}, "count": "1"}, "input": {"bytes": "0100"}}
            done = subprocess.run([sys.executable, "-I", str(ROOT / "tools/line_bridge.py"), "p07-packet-arrays",
                                   "/bin/sh", "-c", trial_other._LOBSTER2_RUNNER + ' "$@"', "p07"],
                                  input=json.dumps(request).encode(), capture_output=True,
                                  env={"PATH": f"{td}:/usr/bin:/bin"})
        self.assertEqual(done.returncode, 91)
        self.assertEqual(outcome(done.returncode, done.stdout, done.stderr, via_bridge=True), ("hold", cc.DUPLICATE))


if __name__ == "__main__":
    unittest.main()
