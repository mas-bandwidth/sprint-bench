"""The go2, java2, python2 and csharp2 suites observe the slot's registered hook returning nil."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import case_ledger  # noqa: E402
import compare_cases  # noqa: E402
import hook_go_jvm_cs as hook  # noqa: E402
import trial_other  # noqa: E402

CARDS = ROOT.parent / "cards"
# Revised cards whose own ledgers are not part of this tree yet: the observation row joins
# their ledger when it lands.
LEDGER_PENDING = {("go2", "p02-int-bits"), ("java2", "t01-table-scalars"), ("csharp2", "p02-int-bits")}


def front(card):
    head = card.read_text(encoding="utf-8")[4:].split("\n---\n", 1)[0]
    return dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)


def cards():
    for lang in sorted(hook.LANGUAGES):
        for card in sorted((CARDS / lang).glob("*.md")):
            yield lang, front(card)["slot"], card


class Contract(unittest.TestCase):
    def test_every_card_of_the_four_languages_is_observed(self):
        seen = set()
        for lang, slot, card in cards():
            text = card.read_text(encoding="utf-8")
            # the contract observed: the brief keeps the registration and asks for nil
            self.assertRegex(text, r"return `?nil`?", card)
            self.assertIn("registerSlot", text, card)
            build, launch = trial_other.recipe(lang, slot, ROOT)
            assets = dict(zip(build[4::2], build[5::2]))
            self.assertEqual(assets["hook_probe_access.go"], hook.access_source(lang))
            self.assertEqual(assets["hook_probe_main.go"], hook.main_source(lang, slot))
            script = build[2]
            self.assertIn(f'-tags "schema_leg_{lang} {hook.BUILD_TAG}"', script)
            # the driver's own compile step runs first and is unchanged
            self.assertLess(script.index("cd .trial-other\n"), script.index("Registered-success hook observation"))
            self.assertEqual(launch[:6], ["/usr/bin/python3", "-I", "-c", hook.ROUTE, slot, "/bin/sh"])
            # the bridged slots stay bridged for the original requests
            self.assertEqual(any("line_bridge.py" in arg for arg in launch), slot != trial_other.P03)
            seen.add((lang, slot))
        self.assertEqual(len(seen), 40)

    def test_each_ledger_is_the_shared_suite_plus_the_observation(self):
        for lang, slot, card in cards():
            meta = front(card)
            if (lang, slot) in LEDGER_PENDING:
                self.assertNotEqual(case_ledger.ledger_path(ROOT, lang, slot), ROOT / "cases" / lang / (slot + ".jsonl"))
                continue
            own = ROOT / "cases" / lang / (slot + ".jsonl")
            self.assertEqual(case_ledger.ledger_path(ROOT, lang, slot), own)
            self.assertEqual(own.read_bytes(), hook.ledger_rows(ROOT / "cases" / (slot + ".jsonl"), slot))
            self.assertEqual(meta["cases_sha256"], hashlib.sha256(own.read_bytes()).hexdigest())
            self.assertEqual(case_ledger.pin_problem(CARDS, ROOT, lang, slot), "")
            self.assertGreaterEqual(int(meta["revision"]), 2)
            rows = compare_cases.cases(slot, own)
            shared = compare_cases.cases(slot, ROOT / "cases" / (slot + ".jsonl"))
            self.assertEqual(rows[:-1], shared)
            request, expected = rows[-1]
            self.assertEqual(json.loads(request), hook.request(slot))
            self.assertEqual(expected, {"ok": True, "value": {"registered": True, "returned_success": True}})

    def test_other_languages_are_unchanged(self):
        for lang in ("c2", "cpp2", "rust2", "js2", "lua2", "moo2", "goose2", "lobster2"):
            for slot in sorted(trial_other.BRIDGED | {trial_other.P03}):
                try:
                    build, launch = trial_other.recipe(lang, slot, ROOT)
                except ValueError:
                    continue
                self.assertNotIn("hook_probe_main.go", build[4:], (lang, slot))
                self.assertNotIn(hook.ROUTE, launch, (lang, slot))
        with self.assertRaises(ValueError):
            hook.step("rust2", "p05-int128-fixed")
        with self.assertRaises(ValueError):
            hook.step("go2", "t22-table-json-write")

    def test_each_language_reads_its_own_registry(self):
        lookups = {"go2": "slotHooks[name]", "csharp2": "slots[name]", "java2": "slots[name]",
                   "python2": "slotRegistry[name]"}
        calls = {"go2": "hook(&ir.Unit{})", "csharp2": "hook(&ir.Unit{})", "java2": "hook()", "python2": "hook.Hook()"}
        for lang, lookup in lookups.items():
            source = hook.access_source(lang)
            self.assertTrue(source.startswith(f"//go:build {hook.BUILD_TAG}\n"))
            self.assertIn(f"package {lang}\n", source)
            self.assertIn(lookup, source)
            self.assertIn(f"return true, {calls[lang]} == nil", source)
            self.assertIn("recover()", source)
            self.assertEqual("v3/ir" in source, lang in hook.TAKES_UNIT)
            main = hook.main_source(lang, "p05-int128-fixed")
            self.assertIn(f'"github.com/mas-bandwidth/schema/v3/internal/codegen/{lang}"', main)
            self.assertIn('SprintBenchHookObservation("p05-int128-fixed")', main)
        self.assertIn('hook.Name == name', hook.access_source("python2"))


class Route(unittest.TestCase):
    """The launch sends only the observation request to the probe."""

    def route(self, request, slot="p05-int128-fixed"):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            probe = tmp / ".trial-other" / "hook-probe"
            probe.parent.mkdir()
            probe.write_text("#!/bin/sh\nprintf 'probe\\n'\n")
            probe.chmod(0o755)
            path = tmp / "request.json"
            path.write_text(json.dumps(request))
            launch = hook.launch(slot, ["/bin/sh", "-c", "printf 'driver %s\\n' \"$1\"", "trial-launch", "token"])
            done = subprocess.run(launch, cwd=tmp, env={"SPRINT_BENCH_REQUEST": str(path), "PATH": "/usr/bin:/bin"},
                                  capture_output=True, text=True)
            return done.returncode, done.stdout

    def test_observation_request_runs_the_probe(self):
        self.assertEqual(self.route(hook.request("p05-int128-fixed")), (0, "probe\n"))

    def test_every_other_request_runs_the_original_launch(self):
        self.assertEqual(self.route({"v": 1, "slot": "p05-int128-fixed", "op": "decode", "params": {}, "input": {}}),
                         (0, "driver token\n"))
        self.assertEqual(self.route(hook.request("p01-const-enum-flags")), (0, "driver token\n"))


class Build(unittest.TestCase):
    """The build step with a stand-in go tool: it compiles the probe from fresh trusted sources."""

    FAKE_GO = """#!/bin/sh
out=""
while [ "$#" -gt 0 ]; do
    if [ "$1" = "-o" ]; then out="$2"; shift; fi
    shift
done
for f in internal/sprintbenchhookprobe/*; do printf '%s\\n' "$f" >> "$GO_SAW"; done
printf '%s\\n' '#!/bin/sh' > "$out"
[ "$FAKE_MODE" != compile ] || exit 1
"""

    def run_step(self, lang, mode, with_go=True):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            runtime = tmp / "repo/internal/codegen" / lang / "runtime"
            runtime.mkdir(parents=True)
            stale = tmp / "repo" / hook.PROBE_PACKAGE
            stale.mkdir(parents=True)
            (stale / "exit_early.go").write_text("package main\n")
            (runtime.parent / hook.ACCESS_FILE).write_text("candidate text\n")
            work = tmp / "repo/.trial-other"
            work.mkdir()
            script, assets = hook.step(lang, "p03-ranged-int")
            for name, text in assets:
                (work / name).write_text(text)
            bin_dir = tmp / "bin"
            bin_dir.mkdir()
            if with_go:
                (bin_dir / "go").write_text(self.FAKE_GO)
                (bin_dir / "go").chmod(0o755)
            saw = tmp / "saw"
            done = subprocess.run(["/bin/sh", "-c", "set -eu\n" + script + "\nprintf '%s' \"$PWD\""], cwd=work,
                                  env={"PATH": str(bin_dir), "FAKE_MODE": mode, "GO_SAW": str(saw),
                                       "runtime": str(runtime)}, capture_output=True, text=True)
            if with_go:
                self.assertEqual(saw.read_text().split(), [hook.PROBE_PACKAGE + "/main.go"])
                self.assertEqual((runtime.parent / hook.ACCESS_FILE).read_text(), hook.access_source(lang))
                self.assertEqual((stale / "main.go").read_text(), hook.main_source(lang, "p03-ranged-int"))
            return done, work

    def test_build_returns_to_the_build_directory(self):
        for lang in sorted(hook.LANGUAGES):
            done, work = self.run_step(lang, "ok")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(Path(done.stdout).resolve(), work.resolve())

    def test_a_package_that_does_not_compile_is_a_build_failure(self):
        self.assertEqual(self.run_step("go2", "compile")[0].returncode, 1)

    def test_missing_go_keeps_its_hold_status(self):
        missing = self.run_step("python2", "ok", with_go=False)[0]
        self.assertTrue(compare_cases.exit_state(str(missing.returncode)).startswith("missing-tool"))


if __name__ == "__main__":
    unittest.main()
