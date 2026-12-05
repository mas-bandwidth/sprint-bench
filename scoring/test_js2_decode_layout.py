"""P02 accepts decoders that consume their width list."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


DRIVER = Path(__file__).resolve().parent / "js2" / "driver_p02.mjs"


@unittest.skipUnless(shutil.which("node"), "Node.js is required")
class DecodeLayoutTest(unittest.TestCase):
    def invoke(self, body, data):
        with tempfile.TemporaryDirectory() as directory:
            slot = Path(directory) / "slot.mjs"
            slot.write_text("export function p02Decode(widths, bytes) {" + body + "}")
            return subprocess.run(
                ["node", str(DRIVER), str(slot), "decode", "3,5", data],
                text=True, capture_output=True, check=True,
            ).stdout.strip()

    def test_decode_can_consume_its_widths(self):
        result = self.invoke(
            "const bits = widths.shift() + widths.shift();"
            "return ['ok', [bytes[0] & 7, bytes[0] >> 3], bits];", "8d",
        )
        self.assertEqual(result, "ok 5 17")

    def test_short_input_uses_requested_layout(self):
        result = self.invoke("widths.length = 0; return ['past_end'];", "-")
        self.assertEqual(result, "refuse past_end")

    def test_wrong_reason_stays_observable(self):
        result = self.invoke("widths.length = 0; return ['nonzero_padding'];", "-")
        self.assertEqual(result, "refuse wrong_refusal_token")


if __name__ == "__main__":
    unittest.main()
