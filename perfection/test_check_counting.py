"""Fail kinds: every finished red attempt is a named fail; only mismatch witnesses a card proof."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check


class FailKind(unittest.TestCase):
    def test_named_kinds(self):
        self.assertEqual(check.fail_kind("referee red: mismatch at case-0004"), "mismatch")
        self.assertEqual(check.fail_kind("referee red: malformed-reply at case-0002"), "malformed-reply")
        self.assertEqual(check.fail_kind("gate build error: the candidate does not compile"), "build-error")
        self.assertEqual(check.fail_kind("referee red: case exited 7"), "case-exit")
        self.assertEqual(check.fail_kind("stock harness: the reply is not JSON"), "harness-reply")
        self.assertEqual(check.fail_kind(""), "unnamed")


if __name__ == "__main__":
    unittest.main()
