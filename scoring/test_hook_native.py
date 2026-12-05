"""Native family generator hook checks (tools/hook_native.py) and the zig p06 describe adapter.

No real time, sockets or network: the shell steps run against stand-in `go`,
`zig` and emitter programs written into a temporary directory.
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
import hook_native  # noqa: E402
import trial_native  # noqa: E402
import trial_other  # noqa: E402

# The slot hooks the BASE packages define for the rust2 slots (internal/codegen/rust2/slots.go).
RUST2_HOOKS = {
    "p01-const-enum-flags": "slotP01ConstEnumFlags", "p02-int-bits": "slotP02IntBits",
    "p03-ranged-int": "slotP03RangedInt", "p04-floats-compressed": "slotP04FloatsCompressed",
    "p05-int128-fixed": "slotP05Int128Fixed", "p06-strings-bytes": "slotP06StringsBytes",
    "p07-packet-arrays": "slotP07PacketArrays", "p08-packet-structs-unions": "slotP08PacketStructsUnions",
    "t01-table-scalars": "slotT01TableScalars", "t04-table-strings-bytes": "slotT04TableStringsBytes",
}
# Emitter helpers whose BASE hook returns only an error: their briefs state no callable
# output yet, so no check applies until a brief revision defines one.
IR_HELPERS = [("odin", "t07-table-fixed-counted-arrays"), ("odin", "f03-block-form"), ("odin", "f04-cook-form"),
              ("zig", "p04-floats-compressed"), ("zig", "t07-table-fixed-counted-arrays")]


def executable(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


class Contracts(unittest.TestCase):
    def test_scope(self):
        for lang in ("c2", "cpp2", "rust2"):
            for slot in hook_native.REGISTERED_SLOTS:
                self.assertTrue(hook_native.applies(lang, slot), (lang, slot))
        self.assertTrue(hook_native.applies("odin", "p03-ranged-int"))
        for pair in IR_HELPERS + [("zig", "p06-strings-bytes"), ("odin", "p04-floats-compressed"), ("go2", "p03-ranged-int")]:
            self.assertFalse(hook_native.applies(*pair), pair)
            with self.assertRaises(ValueError):
                hook_native.sources(*pair)

    def test_rust2_hook_names(self):
        for slot, name in RUST2_HOOKS.items():
            self.assertEqual(hook_native.rust2_hook_name(slot), name)
        with self.assertRaises(ValueError):
            hook_native.rust2_hook_name("p07; rm")

    def test_probe_sources(self):
        for lang, lookup in (("c2", 'slotHookFor("t04-table-strings-bytes")'),
                             ("cpp2", 'slotHooks["t04-table-strings-bytes"]'),
                             ("rust2", 'slotHooks["t04-table-strings-bytes"]')):
            (pkg_name, pkg), (main_name, main) = hook_native.sources(lang, "t04-table-strings-bytes")
            self.assertEqual((pkg_name, main_name), (hook_native.PKG_FILE, hook_native.MAIN_FILE))
            self.assertTrue(pkg.startswith(f"package {lang}\n"))
            self.assertIn(lookup, pkg)
            self.assertIn('return "hook-probe ok t04-table-strings-bytes"', pkg)
            self.assertIn("recover()", pkg)
            self.assertIn(f'"github.com/mas-bandwidth/schema/v3/internal/codegen/{lang}"', main)
        _, rust = hook_native.sources("rust2", "p05-int128-fixed")[0]
        # the named hook, called on a unit, with exactly (nil, nil) as the contracted result
        self.assertIn("reflect.ValueOf(slotP05Int128Fixed).Pointer()", rust)
        self.assertIn("hook(&ir.Unit{", rust)
        self.assertIn("if err != nil", rust)
        self.assertIn("if out != nil", rust)
        _, odin = hook_native.sources("odin", "p03-ranged-int")[0]
        self.assertIn("emitRangedInt(&ir.Unit{", odin)
        self.assertIn("emitRangedInt(nil); err == nil", odin)


class Recipes(unittest.TestCase):
    def test_trial_other_builds_carry_the_probe(self):
        for lang in ("c2", "cpp2", "rust2"):
            for slot in sorted(hook_native.REGISTERED_SLOTS):
                build, launch = trial_other.recipe(lang, slot, ROOT)
                pairs = dict(zip(build[4::2], build[5::2]))
                self.assertEqual(pairs[hook_native.PKG_FILE], hook_native.sources(lang, slot)[0][1])
                self.assertIn(f"go build -tags schema_leg_{lang} -overlay", build[2])
                self.assertIn(f'!= "hook-probe ok {slot}"', build[2])
                self.assertNotIn("hook", " ".join(launch))
        build, _ = trial_other.recipe("js2", "p03-ranged-int", ROOT)
        self.assertNotIn("hook-probe", build[2])

    def test_trial_native_odin(self):
        build, _ = trial_native.recipe("odin", "p03-ranged-int", ROOT)
        self.assertEqual(build[4:7][0], "odin")
        self.assertEqual(build[7:], [text for _, text in hook_native.sources("odin", "p03-ranged-int")])
        self.assertIn('printf \'%s\' "$4" > hook_probe_pkg.go.txt', build[2])
        self.assertIn("go build -tags schema_leg_odin", build[2])
        for slot in ("p04-floats-compressed", "t07-table-fixed-counted-arrays", "f03-block-form", "f04-cook-form"):
            self.assertNotIn("hook-probe", trial_native.recipe("odin", slot, ROOT)[0][2])
        for slot in ("p04-floats-compressed", "t07-table-fixed-counted-arrays"):
            self.assertNotIn("hook-probe", trial_native.recipe("zig", slot, ROOT)[0][2])


class Step(unittest.TestCase):
    """The probe step's exit status for each probe outcome, with a stand-in go."""

    def run_step(self, probe_body, with_go=True):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            pkg = repo / "internal/codegen/c2"
            (pkg / "runtime").mkdir(parents=True)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            if with_go:
                # go build ... -o <out> <dir>: write a probe program that behaves as told
                executable(bin_dir / "go", '#!/bin/sh\nwhile [ "$1" != -o ]; do shift; done\n'
                           f'printf "#!/bin/sh\\n%s\\n" \'{probe_body}\' > "$2"\nchmod +x "$2"\n')
            script = ('set -eu\nruntime="$PWD/internal/codegen/c2/runtime"\n/bin/mkdir .trial-other\ncd .trial-other\n'
                      'while [ "$#" -gt 0 ]; do printf \'%s\' "$2" > "$1"; shift 2; done\n')
            script += hook_native.step("c2", "p07-packet-arrays", '"${runtime%/runtime}"', ".trial-other/hookprobe")
            argv = ["/bin/sh", "-c", script, "build"]
            for name, text in hook_native.sources("c2", "p07-packet-arrays"):
                argv += [name, text]
            env = {"PATH": f"{bin_dir}:/usr/bin:/bin"}
            done = subprocess.run(argv, cwd=repo, env=env, capture_output=True, text=True)
            left = sorted(p.name for p in (repo / ".trial-other").iterdir())
            return done.returncode, done.stderr, left

    def test_success_line_passes_and_cleans_up(self):
        code, _, left = self.run_step("echo hook-probe ok p07-packet-arrays")
        self.assertEqual((code, left), (0, []))

    def test_named_failure_is_red(self):
        code, err, _ = self.run_step("echo the registered hook returned an error")
        self.assertEqual(code, 1)
        self.assertIn("hook-probe: c2/p07-packet-arrays: the registered hook returned an error", err)

    def test_success_line_for_another_slot_is_red(self):
        self.assertEqual(self.run_step("echo hook-probe ok p01-const-enum-flags")[0], 1)

    def test_probe_status_never_reaches_the_scorer(self):
        # a hook that exits the process with a launcher or signal status is still a completed red
        for status in (0, 2, 127, 137):
            code, _, _ = self.run_step(f"exit {status}")
            self.assertEqual(code, 1, status)

    def test_missing_go_is_a_missing_tool(self):
        self.assertEqual(self.run_step("", with_go=False)[0], 127)


class ZigDescribe(unittest.TestCase):
    """scoring/zig/p06/launch.py: a completed failure is one reply; a machine stop is not."""

    def describe(self, emit, zig=None, observe=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adapter = root / "adapter"
            adapter.mkdir()
            (adapter / "launch.py").write_text((ROOT / "zig/p06/launch.py").read_text())
            (adapter / "describe.zig").write_text((ROOT / "zig/p06/describe.zig").read_text())
            executable(adapter / "emit", "#!/bin/sh\n" + emit + "\n")
            bin_dir = root / "bin"
            bin_dir.mkdir()
            if zig is not None:
                body = zig
                if observe is not None:
                    body = f'printf "#!/bin/sh\\n%s\\n" \'{observe}\' > observe\nchmod +x observe\n' + zig
                executable(bin_dir / "zig", "#!/bin/sh\n" + body + "\n")
            request = {"v": 1, "slot": "p06-strings-bytes", "op": "describe",
                       "params": {"fields": [{"name": "a", "layout": "string", "capacity": 3},
                                             {"name": "b", "layout": "bytes", "capacity": 9}]},
                       "input": {"field": "b"}}
            done = subprocess.run([sys.executable, "-I", str(adapter / "launch.py")],
                                  input=json.dumps(request).encode(), capture_output=True,
                                  env={"PATH": f"{bin_dir}:/usr/bin:/bin"})
            return done.returncode, done.stdout.decode()

    def test_observation(self):
        self.assertEqual(self.describe("cat >/dev/null; echo decl", "exit 0", "echo bytes 9"),
                         (0, json.dumps({"ok": True, "value": {"layout": "bytes", "max": "9"}}) + "\n"))

    def test_emitter_failure_is_a_completed_reply(self):
        self.assertEqual(self.describe("cat >/dev/null; echo unsupported >&2; exit 1", "exit 0"),
                         (0, json.dumps({"ok": False, "reason": "emitter_failed"}) + "\n"))

    def test_rejected_declaration_is_a_completed_reply(self):
        self.assertEqual(self.describe("cat >/dev/null", "echo 'error: no member named b' >&2; exit 1"),
                         (0, json.dumps({"ok": False, "reason": "emitted_declaration_rejected"}) + "\n"))

    def test_machine_stops_and_signals_give_no_reply(self):
        self.assertEqual(self.describe("cat >/dev/null", None), (127, ""))
        self.assertEqual(self.describe("cat >/dev/null", "echo 'No space left on device' >&2; exit 1"), (1, ""))
        self.assertEqual(self.describe("kill -9 $$"), (137, ""))


if __name__ == "__main__":
    unittest.main()
