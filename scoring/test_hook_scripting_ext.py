import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import hook_scripting_ext as ext


class RuntimeRecipes(unittest.TestCase):
    def test_metadata_observes_the_language_registry(self):
        for lang, query in (("goose2", "slots[name]"), ("js2", "range slots"), ("lobster2", "slotHooks[name]")):
            with self.subTest(lang=lang):
                source = ext.access_source(lang, "p02-int-bits")
                self.assertIn(query, source)
                self.assertIn('name := "p02-int-bits"', source)
        self.assertNotIn("== nil", ext.access_source("lobster2", "p02-int-bits"))

    def test_lobster_standalone_contract(self):
        self.assertIsNone(ext.runtime_source_body("lobster2"))
        self.assertEqual(ext.native_recipe("lobster2", "p01-const-enum-flags"), ([], "", [], []))

    def test_public_request_in_both_directions(self):
        rows, _, assets, launch = ext.native_recipe("js2", "p07-packet-arrays")
        self.assertEqual([r["request"]["params"]["operation"] for r in rows],
                         ["encode", "decode", "inspect-exports"])
        self.assertEqual(rows[0]["expected"]["value"]["bytes"], (4660).to_bytes(2, "little").hex())
        self.assertEqual(rows[1]["expected"]["value"]["values"], ["4660"])
        self.assertEqual(rows[2]["expected"]["value"], {"missing": []})
        self.assertEqual(rows[2]["request"]["input"]["names"], ["p07Run"])
        self.assertTrue(all("expected" not in json.dumps(r["request"]) for r in rows))
        self.assertIn("scripting-exports.mjs", dict(assets))
        self.assertIn("SPRINT_BENCH_REQUEST", launch[3])

    def test_js_float_probe_runs_in_both_directions_through_assembled_runtime(self):
        rows, _, _, _ = ext.native_recipe("js2", "p04-floats-compressed")
        probe = [row for row in rows if row["request"]["params"].get("layout") == "compressed_probe"]
        self.assertEqual([r["request"]["params"]["operation"] for r in probe], ["encode", "decode"])
        encoded = probe[0]["expected"]["value"]
        raw = int.from_bytes(bytes.fromhex(encoded["bytes"]), "little")
        self.assertEqual(probe[1]["expected"]["value"],
                         {"bits": 24, "boundary": str(raw & 1023), "offset": str(raw >> 10)})
        names = rows[-1]["request"]["input"]["names"]
        self.assertEqual(len(set(names)), 8)
        self.assertIn("p04DecodeCompressedProbe", names)
        self.assertIn("p04EncodeCompressedProbe", names)

    def test_goose_applies_qualified_driver_and_checks_numeric_helpers(self):
        rows, build, assets, _ = ext.native_recipe("goose2", "p04-floats-compressed")
        self.assertIn("goose2.goose", build)
        self.assertIn("goose2::p04_compressed_steps", dict(assets)["scripting-steps.goose"])
        self.assertIn("goose2::p04_compressed_bits", dict(assets)["scripting-steps.goose"])
        self.assertEqual(rows[-1]["expected"]["value"], {"steps": 3, "bits": 2})
