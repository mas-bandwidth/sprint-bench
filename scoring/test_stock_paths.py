from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bench


class StockSolutionTests(unittest.TestCase):
    def test_only_declared_regular_paths_with_text(self):
        paths = ["src/main.c", "notes.txt"]
        for reply in ({"other.txt": "text"}, {"notes.txt": []}):
            with self.subTest(reply=reply), patch.object(bench, "call_endpoint", return_value=json.dumps(reply)):
                with self.assertRaises(bench.ReplyError):
                    bench.stock_solution(None, "brief", paths)
        good = {"src/main.c": "test"}
        with patch.object(bench, "call_endpoint", return_value=json.dumps(good)):
            self.assertEqual(bench.stock_solution(None, "brief", paths), good)
