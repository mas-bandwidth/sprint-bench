import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCORING = Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which("node"), "requires Node")
class FloatEncodeObservationTest(unittest.TestCase):
    def observe(self, width, expression):
        with tempfile.TemporaryDirectory() as directory:
            module = Path(directory) / "candidate.mjs"
            module.write_text(f"export function p04EncodeFloat{width}() {{ return {expression}; }}\n")
            request = {
                "op": "encode",
                "params": {"layout": f"float{width}"},
                "input": {"bits": "0" * (width // 4)},
            }
            return subprocess.run(
                [sys.executable, "-I", str(SCORING / "tools/line_bridge.py"),
                 "p04-floats-compressed", "node", str(SCORING / "js2/driver_p04.mjs"), str(module)],
                input=json.dumps(request), text=True, capture_output=True, timeout=15,
            )

    def test_completed_integer_and_bytes_reach_parent(self):
        for width in (32, 64):
            for count in (width, width - 1, 0, -1):
                with self.subTest(width=width, count=count):
                    observed = self.observe(width, f'["ok", "abcd", {count}]')
                    self.assertEqual(observed.returncode, 0, observed.stderr)
                    self.assertEqual(json.loads(observed.stdout),
                                     {"ok": True, "value": {"bytes": "abcd", "bits": count}})

    def test_ill_typed_return_has_no_completed_reply(self):
        for width in (32, 64):
            for answer in ('["ok", "abcd", "31"]', '["ok", "abc", 32]', 'undefined'):
                with self.subTest(width=width, answer=answer):
                    observed = self.observe(width, answer)
                    self.assertEqual(observed.returncode, 94, observed.stderr)
                    self.assertFalse(observed.stdout.strip())
