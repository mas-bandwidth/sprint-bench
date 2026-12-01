"""Tests for scoring/run_card.py. Run: python3 -m unittest discover scoring.

The export test fetches the real python2 tag from the public schema
repository (a few MB, depth 1); it is the regression test for the
cold-cache race two same-language cards hit at width above 1.
"""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import run_card

PYTHON2_BASE = "711a162d8021ad1486f554f8e95c0af52dabac31"


class SchemaExportRaceTest(unittest.TestCase):
    def test_two_concurrent_exports_share_one_cache(self):
        with tempfile.TemporaryDirectory() as td:
            os.environ["SPRINT_BENCH_CACHE"] = str(Path(td) / "cache")
            errors = []

            def export(n):
                try:
                    dest = Path(td) / f"out{n}"
                    run_card.schema_export(PYTHON2_BASE, "python2", dest)
                    assert (dest / "go.mod").is_file()
                except Exception as exc:  # noqa: BLE001 - reported below
                    errors.append(exc)

            threads = [threading.Thread(target=export, args=(n,)) for n in range(2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(errors, [])
            cached = Path(td) / "cache" / "exports" / f"python2-{PYTHON2_BASE}"
            self.assertTrue(cached.is_dir())


if __name__ == "__main__":
    unittest.main()
