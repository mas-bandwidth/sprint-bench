"""The go2, java2, python2 and csharp2 builds call the slot's registered hook and require nil."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import hook_go_jvm_cs as hook  # noqa: E402
import trial_other  # noqa: E402

CARDS = ROOT.parent / "cards"


def slot_of(card):
    return re.search(r"^slot: (\S+)$", card.read_text(encoding="utf-8"), re.M).group(1)


def build_script(lang, slot):
    build, _ = trial_other.recipe(lang, slot, ROOT)
    return build[2], dict(zip(build[4::2], build[5::2]))


class Contract(unittest.TestCase):
    def test_every_card_of_the_four_languages_is_probed(self):
        seen = set()
        for lang in sorted(hook.LANGUAGES):
            for card in sorted((CARDS / lang).glob("*.md")):
                slot = slot_of(card)
                text = card.read_text(encoding="utf-8")
                # the contract the probe checks: the brief keeps the registration and asks for nil
                self.assertRegex(text, r"return `?nil`?", card)
                self.assertIn("registerSlot", text, card)
                script, assets = build_script(lang, slot)
                self.assertIn(hook.expected_line(slot), script)
                self.assertIn(f"hook-probe {slot} ", script)
                self.assertIn(f'-tags "schema_leg_{lang} {hook.BUILD_TAG}"', script)
                self.assertEqual(assets["hook_probe_access.go"], hook.access_source(lang))
                self.assertEqual(assets["hook_probe_main.go"], hook.main_source(lang))
                self.assertEqual(assets.get("HookProbe.schema"), hook.FIXTURES[slot] if lang in hook.TAKES_UNIT else None)
                # the probe follows the driver's own compile step, which is unchanged
                self.assertLess(script.index("cd .trial-other\n"), script.index("Registered-success hook probe"))
                seen.add((lang, slot))
        self.assertEqual(len(seen), 40)

    def test_other_languages_are_unchanged(self):
        for lang in ("c2", "cpp2", "rust2", "js2", "lua2", "moo2", "goose2", "lobster2"):
            for slot in sorted(trial_other.BRIDGED | {trial_other.P03}):
                try:
                    build, _ = trial_other.recipe(lang, slot, ROOT)
                except ValueError:
                    continue
                self.assertNotIn("hook probe", build[2], (lang, slot))
                self.assertNotIn("hook_probe_main.go", build[4:], (lang, slot))
        with self.assertRaises(ValueError):
            hook.step("rust2", "p05-int128-fixed")
        with self.assertRaises(ValueError):
            hook.step("go2", "t22-table-json-write")

    def test_each_language_reads_its_own_registry(self):
        lookups = {"go2": "slotHooks[name]", "csharp2": "slots[name]", "java2": "slots[name]",
                   "python2": "slotRegistry[name]"}
        for lang, lookup in lookups.items():
            source = hook.access_source(lang)
            self.assertIn(f"package {lang}\n", source)
            self.assertIn(lookup, source)
            self.assertTrue(source.startswith(f"//go:build {hook.BUILD_TAG}\n"))
            call = "h(u)" if lang in hook.TAKES_UNIT else ("s.Hook()" if lang == "python2" else "h()")
            self.assertIn("return true, " + call, source)
            main = hook.main_source(lang)
            self.assertIn(f'"github.com/mas-bandwidth/schema/v3/internal/codegen/{lang}"', main)
            self.assertEqual("compiler.New().Load" in main, lang in hook.TAKES_UNIT)
            self.assertIn("recover()", main)

    def test_fixtures_declare_one_unit_each(self):
        self.assertEqual(set(hook.FIXTURES), set(hook.SLOTS))
        for slot, text in hook.FIXTURES.items():
            self.assertTrue(text.startswith("package hookprobe\n"), slot)
            kind = "table " if slot.startswith("t") else "type "
            self.assertIn(kind + "Probe", text, slot)


FAKE_GO = """#!/bin/sh
out=""
while [ "$#" -gt 0 ]; do
    if [ "$1" = "-o" ]; then out="$2"; shift; fi
    shift
done
for f in internal/sprintbenchhookprobe/*; do printf '%s\\n' "$f" >> "$GO_SAW"; done
printf '%s\\n' '#!/bin/sh' "mode=$FAKE_MODE" \\
  'case "$mode" in' \\
  '  ok) printf "sprint-bench hook probe: %s: registered, returned nil\\n" "$1" ;;' \\
  '  wrong) printf "sprint-bench hook probe: %s: registered, returned nil\\n" other ;;' \\
  '  error) printf "%s\\n" "the hook returned an error" >&2; exit 1 ;;' \\
  '  silent) exit 0 ;;' \\
  '  signal) kill -9 $$ ;;' \\
  'esac' > "$out"
/bin/chmod +x "$out"
[ "$FAKE_MODE" != compile ] || exit 1
"""


class Shell(unittest.TestCase):
    """The probe step's own exit status, with a stand-in go tool and probe."""

    def run_step(self, lang, slot, mode, with_go=True):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            repo = tmp / "repo"
            runtime = repo / "internal/codegen" / lang / "runtime"
            runtime.mkdir(parents=True)
            stale = repo / hook.PROBE_PACKAGE
            stale.mkdir(parents=True)
            (stale / "exit_early.go").write_text("package main\n")
            (runtime.parent / hook.ACCESS_FILE).write_text("candidate text\n")
            work = repo / ".trial-other"
            work.mkdir()
            script, assets = hook.step(lang, slot)
            for name, text in assets:
                (work / name).write_text(text)
            bin_dir = tmp / "bin"
            bin_dir.mkdir()
            if with_go:
                (bin_dir / "go").write_text(FAKE_GO)
                (bin_dir / "go").chmod(0o755)
            saw = tmp / "saw"
            env = {"PATH": str(bin_dir), "FAKE_MODE": mode, "GO_SAW": str(saw),
                   "runtime": str(runtime)}
            done = subprocess.run(["/bin/sh", "-c", "set -eu\n" + script + "\nprintf done"], cwd=work, env=env,
                                  capture_output=True, text=True)
            if with_go:
                self.assertEqual(saw.read_text().split(), [hook.PROBE_PACKAGE + "/main.go"])
                self.assertEqual((runtime.parent / hook.ACCESS_FILE).read_text(), hook.access_source(lang))
            return done

    def test_nil_return_passes_and_returns_to_the_build_directory(self):
        for lang in sorted(hook.LANGUAGES):
            done = self.run_step(lang, "p05-int128-fixed", "ok")
            self.assertEqual((done.returncode, done.stdout), (0, "done"), done.stderr)

    def test_hook_error_wrong_line_or_no_line_is_red(self):
        for mode in ("error", "wrong", "silent", "compile"):
            done = self.run_step("go2", "p02-int-bits", mode)
            self.assertEqual(done.returncode, 1, mode)
            self.assertNotIn("done", done.stdout)
        self.assertIn("without its result line", self.run_step("java2", "t01-table-scalars", "silent").stderr)

    def test_missing_go_or_a_signal_stays_a_hold_status(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import compare_cases
        missing = self.run_step("python2", "p01-const-enum-flags", "ok", with_go=False)
        self.assertEqual(missing.returncode, 127)
        self.assertTrue(compare_cases.exit_state(str(missing.returncode)).startswith("missing-tool"))
        killed = self.run_step("csharp2", "p03-ranged-int", "signal")
        self.assertEqual(compare_cases.exit_state(str(killed.returncode)), "signal 9")


if __name__ == "__main__":
    unittest.main()
