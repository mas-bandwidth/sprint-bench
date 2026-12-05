"""The scripting slot observations use the BASE registry and generated runtime."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import hook_cases
import hook_scripting as hook
import trial_other


class ScriptingHookTests(unittest.TestCase):
    def test_catalog_schedules(self):
        seen = set()
        for lang in hook.EXTENSIONS:
            for card in (ROOT.parent / "cards" / lang).glob("*.md"):
                head = card.read_text().split("---", 2)[1]
                slot = next(line.split(": ", 1)[1] for line in head.splitlines() if line.startswith("slot: "))
                self.assertTrue(hook.applies(lang, slot))
                ledger = ROOT / "cases" / (slot + ".jsonl")
                schedule = hook_cases.case_list(lang, slot, ledger)
                observed = [case for case in schedule if case.source == "hook"]
                self.assertEqual([case.id for case in observed], [f"case-hook-{n}" for n in range(len(observed))])
                self.assertEqual(json.loads(observed[0].payload)["op"], "registered-slot")
                self.assertTrue(observed[0].expected["value"]["registered"])
                if lang in ("lua2", "moo2"):
                    self.assertEqual(len(observed), 3 if (lang, slot) == ("moo2", "p04-floats-compressed") else 2)
                    self.assertEqual(json.loads(observed[1].payload)["op"], "assembled-runtime")
                for case in observed:
                    self.assertNotIn("expected", json.loads(case.payload))
                seen.add((lang, slot))
        self.assertEqual(len(seen), 50)

    def test_go_contracts_and_runtime_source(self):
        for lang, lookup, source in (("lua2", "slotsByName", "buildRuntime()"),
                                     ("moo2", "slots[", "runtimeSource")):
            build, launch = trial_other.recipe(lang, "t01-table-scalars", ROOT)
            assets = dict(zip(build[4::2], build[5::2]))
            accessor = assets["scripting-access.go"]
            self.assertIn(lookup, accessor)
            self.assertIn(source, accessor)
            self.assertNotIn("returned_success", accessor)
            self.assertNotIn("expected", assets["scripting-reader.py"])
            self.assertIn("scripting-hook --runtime", build[2])
            self.assertIn(hook.ROUTE, launch)

    def test_original_requests_still_go_to_original_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = Path(tmp) / "request"
            request.write_text(json.dumps({"op": "encode", "slot": "t01-table-scalars"}))
            command = hook.launch("moo2", "t01-table-scalars",
                                  [sys.executable, "-c", "print('standalone')"])
            # Local interpreters may live outside the Linux image.
            command[0] = sys.executable
            run = subprocess.run(command, capture_output=True, check=True,
                                 env={**os.environ, "SPRINT_BENCH_REQUEST": str(request)})
            self.assertEqual(run.stdout, b"standalone\n")

    def test_native_reader_preserves_output_and_status(self):
        reader = ROOT / "tools/scripting_reader.py"
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / ".trial-other").mkdir()
            request = work / "request"
            request.write_text(json.dumps({"input": {"tokens": ["12", "23"]}}))
            env = {**os.environ, "SPRINT_BENCH_REQUEST": str(request)}
            cmd = [sys.executable, str(reader), sys.executable, "-c",
                   'import sys; print(*sys.argv[1:]); print("extra"); sys.exit(7)']
            run = subprocess.run(cmd, cwd=work, env=env, capture_output=True)
            self.assertEqual((run.returncode, run.stdout), (7, b"12 23\nextra\n"))
            dead = subprocess.run([sys.executable, str(reader), "./absent"], cwd=work, env=env)
            self.assertEqual(dead.returncode, 127)


if __name__ == "__main__":
    unittest.main()
