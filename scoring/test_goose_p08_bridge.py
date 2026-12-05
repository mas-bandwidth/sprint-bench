import runpy
import unittest
from pathlib import Path

bridge = runpy.run_path(str(Path(__file__).parent / "tools/line_bridge.py"))
slot = "p08-packet-structs-unions"


class GooseAppendBridge(unittest.TestCase):
    def setUp(self):
        self.request = {
            "op": "encode", "params": {"layout": "HoldsUneven", "goose_append": True},
            "input": {"arguments": ["0", "0", "0", "0"]},
        }

    def test_observation_routes_to_native_arguments(self):
        self.assertEqual(bridge["tokens"](slot, self.request), [
            "encode-buffer", "HoldsUneven", "0", "0", "0", "0",
        ])
        self.request["input"]["arguments"][0] = str(1 << 64)
        with self.assertRaises(ValueError):
            bridge["tokens"](slot, self.request)

    def test_complete_wrong_result_reaches_parent(self):
        result = bridge["answer"](slot, self.request, "observed -9 - 41")
        self.assertEqual(result["value"], {"status": "-9", "output": ["41"]})
        result = bridge["answer"](slot, self.request, "observed 0 -1")
        self.assertEqual(result["value"], {"status": "0", "bits": -1, "output": []})

    def test_rejects_missing_witness(self):
        for line in ("refuse invalid_value", "observed 0 -", "observed 5 0", "observed 0 5 non-integer"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                bridge["answer"](slot, self.request, line)


if __name__ == "__main__":
    unittest.main()
