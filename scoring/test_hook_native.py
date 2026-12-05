"""Native family generator hook checks (tools/hook_native.py) and the zig p06 describe adapter.

No real time, sockets or network: the shell steps run against stand-in `go`,
`zig` and emitter programs written into a temporary directory.
"""
import json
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

    def test_observer_sources(self):
        for lang, lookup in (("c2", 'slotHookFor("t04-table-strings-bytes")'),
                             ("cpp2", 'slotHooks["t04-table-strings-bytes"]'),
                             ("rust2", 'slotHooks["t04-table-strings-bytes"]')):
            (pkg_name, pkg), (main_name, main) = hook_native.sources(lang, "t04-table-strings-bytes")
            self.assertEqual((pkg_name, main_name), (hook_native.PKG_FILE, hook_native.MAIN_FILE))
            self.assertTrue(pkg.startswith(f"package {lang}\n"))
            self.assertIn(f"hook, present := {lookup}", pkg)
            self.assertIn("recover()", pkg)
            self.assertIn(f'"github.com/mas-bandwidth/schema/v3/internal/codegen/{lang}"', main)
        _, rust = hook_native.sources("rust2", "p05-int128-fixed")[0]
        # called on a unit, with exactly (nil, nil) as the contracted result
        self.assertIn('files, err := hook(&ir.Unit{Package: "probe"})', rust)
        self.assertIn('observation["nil_files"] = files == nil', rust)
        self.assertIn('observation["returned_success"] = err == nil', rust)
        _, odin = hook_native.sources("odin", "p03-ranged-int")[0]
        self.assertIn('emitRangedInt(&ir.Unit{Package: "probe"}) == nil', odin)
        self.assertIn("emitRangedInt(nil) != nil", odin)

    def test_expected_and_hook_rows(self):
        self.assertEqual(hook_native.expected("c2", "p01-const-enum-flags"),
                         {"ok": True, "value": {"registered": True, "returned_success": True}})
        self.assertEqual(hook_native.expected("rust2", "p05-int128-fixed")["value"],
                         {"registered": True, "returned_success": True, "nil_files": True})
        self.assertEqual(hook_native.hook_rows("cpp2", "p02-int-bits"), [{
            "request": {"v": 1, "slot": "p02-int-bits", "op": hook_native.OP, "params": {}, "input": {}},
            "expected": {"ok": True, "value": {"registered": True, "returned_success": True}}}])

    def test_case_list_appends_the_hook_case_once(self):
        import hook_cases
        ledger = ROOT / "cases/p01-const-enum-flags.jsonl"
        before = ledger.read_bytes()
        cases = hook_cases.case_list("c2", "p01-const-enum-flags", ledger)
        self.assertEqual([c.id for c in cases if c.source == "hook"], ["case-hook-0"])
        self.assertEqual(cases[-1].expected, hook_native.expected("c2", "p01-const-enum-flags"))
        self.assertEqual(json.loads(cases[-1].payload)["op"], hook_native.OP)
        self.assertEqual(ledger.read_bytes(), before)
        for lang in ("js2", "zig"):
            self.assertFalse([c for c in hook_cases.case_list(lang, "p01-const-enum-flags", ledger)
                              if c.source == "hook"] and hook_cases._family(lang, "p01-const-enum-flags") is hook_native)


class Recipes(unittest.TestCase):
    def test_trial_other_builds_and_routes_the_observer(self):
        for lang in ("c2", "cpp2", "rust2"):
            for slot in sorted(hook_native.REGISTERED_SLOTS):
                build, launch = trial_other.recipe(lang, slot, ROOT)
                pairs = dict(zip(build[4::2], build[5::2]))
                self.assertEqual(pairs[hook_native.PKG_FILE], hook_native.sources(lang, slot)[0][1])
                self.assertIn(f"go build -tags schema_leg_{lang} -overlay", build[2])
                self.assertEqual(launch[:8], ["/usr/bin/python3", "-I", "-c", hook_native.ROUTE, slot,
                                              hook_native.OP, "./.trial-hook/inspect", "/bin/sh"])
                if slot != "p03-ranged-int":
                    # the bridged launch is kept, and still read as bridged by the parent
                    self.assertTrue(any("line_bridge.py" in arg for arg in launch))
        build, launch = trial_other.recipe("js2", "p03-ranged-int", ROOT)
        self.assertNotIn(".trial-hook/inspect", build[2] + " ".join(launch))

    def test_trial_native_odin(self):
        build, launch = trial_native.recipe("odin", "p03-ranged-int", ROOT)
        self.assertEqual(build[7:], [text for _, text in hook_native.sources("odin", "p03-ranged-int")])
        self.assertIn('printf \'%s\' "$4" > hook_observer_pkg.go.txt', build[2])
        self.assertIn("go build -tags schema_leg_odin", build[2])
        self.assertEqual(launch[4:7], ["p03-ranged-int", hook_native.OP, "./.trial-hook/inspect"])
        for slot in ("p04-floats-compressed", "t07-table-fixed-counted-arrays", "f03-block-form", "f04-cook-form"):
            self.assertNotIn("hook", trial_native.recipe("odin", slot, ROOT)[0][2])
        for slot in ("p04-floats-compressed", "t07-table-fixed-counted-arrays", "p06-strings-bytes"):
            self.assertNotIn(hook_native.OP, " ".join(trial_native.recipe("zig", slot, ROOT)[1]))


class Step(unittest.TestCase):
    """The observer build step and the case route, with stand-in programs."""

    def build(self, with_go=True):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        repo = root / "repo"
        (repo / "internal/codegen/c2/runtime").mkdir(parents=True)
        bin_dir = root / "bin"
        bin_dir.mkdir()
        if with_go:
            # go build ... -o <out> <dir>: write an observer that prints a fixed reply
            executable(bin_dir / "go", '#!/bin/sh\nwhile [ "$1" != -o ]; do shift; done\n'
                       'printf "#!/bin/sh\\necho observed\\n" > "$2"\nchmod +x "$2"\n')
        script = ('set -eu\nruntime="$PWD/internal/codegen/c2/runtime"\n/bin/mkdir .trial-other\ncd .trial-other\n'
                  'while [ "$#" -gt 0 ]; do printf \'%s\' "$2" > "$1"; shift 2; done\n')
        script += hook_native.build_step("c2", "p07-packet-arrays", '"${runtime%/runtime}"')
        argv = ["/bin/sh", "-c", script, "build"]
        for name, text in hook_native.sources("c2", "p07-packet-arrays"):
            argv += [name, text]
        # A Linux worker may have a real Go under /usr/bin. The shell step uses
        # absolute paths for every utility except the deliberately missing go.
        path = f"{bin_dir}:/usr/bin:/bin" if with_go else str(bin_dir)
        done = subprocess.run(argv, cwd=repo, env={"PATH": path}, capture_output=True)
        return done.returncode, repo

    def test_build_leaves_only_the_observer(self):
        code, repo = self.build()
        self.assertEqual(code, 0)
        self.assertEqual(sorted(p.name for p in (repo / ".trial-hook").iterdir()), ["inspect"])
        self.assertEqual(list((repo / ".trial-other").iterdir()), [])

    def test_missing_go_is_a_missing_tool(self):
        self.assertEqual(self.build(with_go=False)[0], 127)

    def route(self, repo, request):
        path = repo / "request.json"
        path.write_text(json.dumps(request))
        launch = hook_native.wrap_launch("c2", "p07-packet-arrays", ["/bin/sh", "-c", "echo original"])
        done = subprocess.run(launch, cwd=repo, capture_output=True, text=True,
                              env={"PATH": "/usr/bin:/bin", "SPRINT_BENCH_REQUEST": str(path)})
        return done.returncode, done.stdout

    def test_route(self):
        _, repo = self.build()
        ask = {"v": 1, "slot": "p07-packet-arrays", "op": hook_native.OP, "params": {}, "input": {}}
        self.assertEqual(self.route(repo, ask), (0, "observed\n"))
        self.assertEqual(self.route(repo, {**ask, "op": "encode"}), (0, "original\n"))
        self.assertEqual(self.route(repo, {**ask, "slot": "p08-packet-structs-unions"}), (0, "original\n"))
        (repo / ".trial-hook/inspect").unlink()
        self.assertEqual(self.route(repo, ask)[0], 127)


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
