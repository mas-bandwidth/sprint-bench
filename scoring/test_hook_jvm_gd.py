"""JVM second declarations and the GDScript t07 carrier observations (no real time, sockets or network)."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import case_ledger
import compare_cases
import hook_jvm_gd
import trial_gd
import trial_jvm

T07 = "t07-table-fixed-counted-arrays"
PRIVATE_LEDGERS = {("kotlin", "t04-table-strings-bytes"), ("kotlin", "t05-table-blobs")}


class SecondDeclarations(unittest.TestCase):
    def test_each_card_builds_two_units_and_scores_both(self):
        for (lang, slot), (alias, published, path, filename) in trial_jvm._SECOND_UNITS.items():
            with self.subTest(lang=lang, slot=slot):
                build, launch = trial_jvm.recipe(lang, slot, ROOT)
                units = json.loads(build[-3])
                self.assertEqual(list(units), [published, alias])
                self.assertEqual(units[alias], {filename: (ROOT / path).read_text(encoding="utf-8")})
                self.assertEqual((build[-1], launch[-1]), (alias, alias))
                # The language's own ledger is pinned by its card, extends the
                # slot's ledger and observes the alternate declaration.
                problem = case_ledger.pin_problem(ROOT.parent / "cards", ROOT, lang, slot)
                ledger = case_ledger.ledger_path(ROOT, lang, slot)
                if (lang, slot) in PRIVATE_LEDGERS:
                    # Held by the private referee: only its digest is public.
                    if ledger.parent == ROOT / "cases":
                        self.assertTrue(problem.startswith("missing case ledger"), problem)
                    else:
                        self.assertEqual(problem, "")
                        requests = compare_cases.cases(slot, ledger)
                        names = {json.loads(request)["params"]["unit"] for request, _ in requests}
                        self.assertEqual(names, {published, alias})
                    continue
                if (lang, slot) != ("scala", "t01-table-scalars"):  # its pin is revised with the card elsewhere
                    self.assertEqual(problem, "")
                rows = compare_cases.cases(slot, ledger)
                shared = compare_cases.cases(slot, ROOT / "cases" / (slot + ".jsonl"))
                self.assertEqual(rows[:len(shared)], shared)
                extra = [json.loads(request)["params"] for request, _ in rows[len(shared):]]
                self.assertTrue(extra)
                self.assertTrue(all(p["unit"] == alias for p in extra))

    def test_alternate_shares_package_root_and_field_names(self):
        def shape(text):
            text = re.sub(r"//[^\n]*", "", text)
            package = re.search(r"^package (\w+)", text, re.M).group(1)
            tables = {}
            for name, body in re.findall(r"table (\w+)\s*\{([^}]*)\}", text):
                tables[name] = sorted(line.split()[0] for line in body.strip().splitlines() if line.strip())
            return package, tables
        primary = {"t01-table-scalars": "jvm/t01/Pilot.schema", "t04-table-strings-bytes": "jvm/t04/Note.schema",
                   "t05-table-blobs": "jvm/t05/Assets.schema", "t06-table-by-value-pointers": "jvm/t06/Graph.schema", "t08-table-unbounded-lists": "jvm/t08/Wides.schema",
                   "t09-table-pointer-lists": "jvm/t09/Shared.schema"}
        for (_, slot), (_, _, path, _) in trial_jvm._SECOND_UNITS.items():
            with self.subTest(slot=slot):
                a = (ROOT / primary[slot]).read_text(encoding="utf-8")
                b = (ROOT / path).read_text(encoding="utf-8")
                if slot == "t05-table-blobs":
                    self.assertEqual(a.count("thumb *bytes"), 1)
                    self.assertEqual(a.replace("thumb *bytes", "preview *bytes"), b)
                else:
                    self.assertEqual(shape(a), shape(b))
                self.assertNotEqual(re.sub(r"//[^\n]*", "", a), re.sub(r"//[^\n]*", "", b))

    def test_launch_selects_artifact_and_names_the_published_unit(self):
        for (lang, slot), (alias, published, _, _) in trial_jvm._SECOND_UNITS.items():
            with self.subTest(lang=lang, slot=slot):
                _, launch = trial_jvm.recipe(lang, slot, ROOT)
                program = launch[3].removesuffix("sys.exit(main())\n")
                with tempfile.TemporaryDirectory() as tmp, patch.object(sys, "argv", ["runner", *launch[4:]]):
                    request = Path(tmp) / "in"
                    seen = []
                    ns = {}
                    exec(program, ns)
                    ns["launch"] = lambda jar, body: seen.append((jar.name, json.loads(body))) or 0
                    with patch.dict(ns["os"].environ, SPRINT_BENCH_REQUEST=str(request)):
                        for unit in (published, alias):
                            request.write_text(json.dumps(dict(v=1, slot=slot, op="decode", params=dict(unit=unit, root="R"),
                                                               input=dict(bytes=""))))
                            self.assertEqual(ns["main"](), 0)
                self.assertEqual([jar for jar, _ in seen], ["0.jar", "1.jar"])
                self.assertEqual([body["params"]["unit"] for _, body in seen], [published, published])

    def test_unit_file_names_stay_inside_the_unit(self):
        build, _ = trial_jvm.recipe("scala", "t01-table-scalars", ROOT)
        program = build[3].removesuffix("sys.exit(main())\n")
        units = json.loads(build[4 + 3])
        units["t01alternate"] = {"../escape.schema": "x"}
        argv = [*build[4:7], json.dumps(units), *build[8:]]
        with tempfile.TemporaryDirectory() as tmp, patch.object(sys, "argv", ["runner", *argv]):
            ns = {}
            exec(program, ns)
            root = Path(tmp)
            pilot = root / "tables/t01pilot/Pilot.schema"
            pilot.parent.mkdir(parents=True)
            pilot.write_text("x")
            ns.update(repo=root, assets=root / "assets", tool=lambda _: Path("/bin/true"), run=lambda *a, **k: None,
                      compile_unit=lambda *a: None, scala_libraries=lambda _: "")
            with self.assertRaises(ValueError):
                ns["main"]()
            self.assertFalse((root / "escape.schema").exists())


class GdT07Carrier(unittest.TestCase):
    def test_hook_rows_are_fixed(self):
        self.assertTrue(hook_jvm_gd.applies("gdscript", T07))
        for lang, slot in (("kotlin", "t01-table-scalars"), ("scala", "t09-table-pointer-lists"), ("gdscript", "t08-table-unbounded-lists")):
            self.assertFalse(hook_jvm_gd.applies(lang, slot))
        rows = hook_jvm_gd.hook_rows("gdscript", T07)
        self.assertEqual(rows, hook_jvm_gd.hook_rows("gdscript", T07))
        self.assertEqual([r["request"]["op"] for r in rows], ["registered-slot", "carrier-default-values"])
        for r in rows:
            self.assertEqual(r["request"], {"v": 1, "slot": T07, "op": r["request"]["op"], "params": {}, "input": {}})
        self.assertEqual(set(rows[0]["expected"]["value"]), set(hook_jvm_gd.CARRIER_KEYS))
        self.assertTrue(all(rows[0]["expected"]["value"].values()))
        self.assertEqual(rows[1]["expected"]["value"]["items"], {"type": "integer-sequence", "elements": ["0", "0"]})
        self.assertEqual(rows[1]["expected"]["value"]["slots"], {"type": "integer-sequence", "elements": ["0", "0", "0"]})

    def test_born_counts_follow_the_basket_declaration(self):
        text = (ROOT / "jvm/t07/Basket.schema").read_text(encoding="utf-8")
        self.assertRegex(text, r"items\s+\[%d\.\.\d+\]int32" % hook_jvm_gd.BORN["items"])
        self.assertRegex(text, r"slots\s+\[%d\]int16" % hook_jvm_gd.BORN["slots"])

    def test_build_compiles_the_observer_into_the_candidate_package(self):
        build, launch = trial_gd.recipe(T07, ROOT)
        script = build[2]
        self.assertIn("-overlay .trial-gd/observe-src/overlay.json", script)
        self.assertIn("internal/codegen/gdscript/zz_trial_t07_observer.go", script)
        self.assertIn("exit 125", script)  # an occupied observer path is refused, never overwritten
        self.assertIn("func TrialSlotCarrier(", build[6])
        self.assertIn("func TrialBasketDefaultModule(", build[6])
        self.assertIn("func live(", build[8])
        self.assertEqual(build[9], (ROOT / "jvm/t07/Basket.schema").read_text(encoding="utf-8"))

    def test_launch_routes_each_op(self):
        _, launch = trial_gd.recipe(T07, ROOT)
        select = launch[-1]
        for op, want in (("carrier", ["./carrier"]), ("registered-slot", ["./observe", "Basket.schema"]),
                         ("decode", "godot-main"), ("carrier-default-values", "observe-emit")):
            with self.subTest(op=op), tempfile.TemporaryDirectory() as tmp:
                request = Path(tmp) / "req.json"
                request.write_text(json.dumps({"v": 1, "slot": T07, "op": op, "params": {}, "input": {}}))
                godot = Path(tmp) / "godot"
                godot.write_text("")
                godot.chmod(0o700)
                calls = []

                class Stop(Exception):
                    pass

                def execv(path, argv):
                    calls.append(argv)
                    raise Stop

                def run(argv, **kw):
                    calls.append(argv)
                    raise Stop
                import os
                import subprocess
                with patch.object(os, "execv", execv), patch.object(subprocess, "run", run), \
                        patch.dict(os.environ, SPRINT_BENCH_REQUEST=str(request), GODOT=str(godot)):
                    with self.assertRaises(Stop):
                        exec(select, {"__name__": "__main__"})
                if want == "godot-main":
                    self.assertEqual(calls[0][0], str(godot))
                    self.assertIn("res://main.gd", calls[0])
                elif want == "observe-emit":
                    self.assertEqual(calls[0][:2], ["./observe", "Basket.schema"])
                    self.assertEqual(len(calls[0]), 3)
                else:
                    self.assertEqual(calls[0], want)


if __name__ == "__main__":
    unittest.main()
