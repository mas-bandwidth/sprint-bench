"""Unit tests for perfection/prove.py and its transforms. No real time, sockets, network or scorer.

Run: python3 -m unittest perfection/test_prove.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prove  # noqa: E402
from controls import mutants, transforms  # noqa: E402

CARD = "python2/ranged-integers"
ORIGINAL = "def check(lo, v, hi):\n    return lo <= v and v <= hi\n\ndef refuse():\n    return 'range'\n"
VERDICT = {"card": CARD, "slot": "p03-ranged-int", "revision": 1, "base": "x", "gate_exit": 0}


def out(verdict, gate, referee, body="", cause=""):
    v = dict(VERDICT, gate=gate, referee=referee, verdict=verdict, cause=cause)
    return body + json.dumps(v) + "\n"


class FakeScorer:
    """Stands in for ./run.sh: decides from the submitted files, records every call."""

    def __init__(self):
        self.calls = []
        self.mutants = 0

    def __call__(self, root, card, solution):
        files = {str(p.relative_to(solution)): p.read_text() for p in solution.rglob("*") if p.is_file()}
        self.calls.append(files)
        runtime = next((t for k, t in files.items() if "/runtime/" in k), None)
        test = next((t for k, t in files.items() if k.endswith("_test.go")), "")
        if not files:
            return 1, out("fail", "fail", "red", cause="gate test failure"), ""
        if "perfection control (exit0)" in (runtime or ""):
            return 1, out("hold", "pass", "hold", cause="referee: missing-output: case-0000 printed no record"), ""
        if "perfection control (twice)" in (runtime or ""):
            return 1, out("fail", "pass", "red", "case-0000: exit=0 expected one record\n"), ""
        if "perfection control (gate-missing)" in test:
            return 1, out("hold", "hold", "green", cause="gate incomplete"), ""
        if runtime is not None and runtime != ORIGINAL:
            self.mutants += 1
            if self.mutants == 1:  # the first mutant does not build: the search must go on
                return 1, out("fail", "pass", "red", "build: exit=1 | stderr: ...SyntaxError\n"), ""
            if runtime.strip() == "broken":
                return 1, out("fail", "fail", "red", cause="gate test failure"), ""
            return 1, out("fail", "pass", "red", "REFEREE_VERDICT=red\ncase-0003: exit=0 mismatch: expected 1 got 2\n"), ""
        return 0, out("pass", "pass", "green"), ""


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.card = prove.load_card(prove.ROOT, CARD)
        self.tree = self.tmp / "tree"
        for rel in self.card["paths"]:
            p = self.tree / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if "/runtime/" in rel:
                p.write_text(ORIGINAL)
            elif rel.endswith("_test.go"):
                p.write_text("package python2\n\nimport \"testing\"\n\n"
                             f"func {self.card['tests'][0]}(t *testing.T) {{\n}}\n\n"
                             f"func {self.card['tests'][1]}(t *testing.T) {{\n}}\n")
            else:
                p.write_text("package x\n")
        (self.tree / "unrelated.txt").write_text("never submitted")
        self.scorer = FakeScorer()
        self.logs = []
        self.prover = prove.Prover(prove.ROOT, self.tmp / "receipts", scorer=self.scorer,
                                   clock=lambda: "2026-12-04T00:00:00Z", host="linux-x86_64", private_out=self.tmp / "archive", log=self.logs.append)

    def archived(self, path):
        public = json.loads(path.read_bytes())
        return json.loads((self.prover.private_out / (public["raw_sha256"] + ".json")).read_bytes())

    def tearDown(self):
        self.td.cleanup()


class CardTest(Base):
    def test_card_fields_come_from_the_card_and_panel(self):
        c = self.card
        self.assertEqual(c["language"], "python2")
        self.assertEqual(c["tests"], ["TestSlot_Python2_P03RangedInt", "TestSlot_Python2_P03RangedIntNegativeControl"])
        self.assertEqual(len(c["brief_sha256"]), 64)
        self.assertTrue(c["reasons"])
        self.assertEqual(prove.implementation_files(c)[0], "internal/codegen/python2/runtime/slot_p03-ranged-int.py")
        self.assertTrue(prove.test_file(c).endswith("_test.go"))

    def test_reference_is_exactly_the_paths_files(self):
        ref = prove.read_reference(self.card, self.tree)
        self.assertEqual(set(ref), {p for p in self.card["paths"]})
        self.assertNotIn("unrelated.txt", ref)

    def test_verdict_is_the_last_line_only(self):
        forged = '{"verdict": "pass"}\n' + out("fail", "fail", "red")
        self.assertEqual(prove.verdict_line(forged)["verdict"], "fail")
        self.assertIsNone(prove.verdict_line("no json here\n"))
        self.assertIsNone(prove.verdict_line(""))

    def test_red_kinds(self):
        def kind(text):
            v = prove.verdict_line(text)
            return prove.red_kind(v, prove.referee_lines(text))
        self.assertEqual(kind(out("fail", "pass", "red", "case-0001: exit=0 mismatch: expected a got b\n")), "named-mismatch")
        self.assertEqual(kind(out("fail", "pass", "red", "case-0001: exit=0 expected one record: x\n")), "named-malformed")
        self.assertEqual(kind(out("fail", "pass", "red", "case-0001: exit=1 case exited nonzero\n")), "case-exit")
        self.assertEqual(kind(out("fail", "pass", "red", "build: exit=1\ncase-0000: exit=missing x\n")), "build")
        self.assertEqual(kind(out("pass", "pass", "green", "case-0000: exit=0 ok\n")), "not-red")


class ProverTest(Base):
    def test_base_red_and_idempotence(self):
        r = self.prover.base_red(self.card)
        self.assertTrue(r["meets_bar"])
        self.assertEqual(r["submitted"], {})
        self.assertEqual(r["host"], "linux-x86_64")
        self.assertEqual(r["scoring_sha256"], self.card["scoring_sha256"])
        self.prover.base_red(self.card)
        self.assertEqual(len(self.scorer.calls), 1)

    def test_full_card(self):
        s = self.prover.prove(self.card, self.tree, "test")
        d = self.tmp / "receipts" / "python2" / "ranged-integers"
        ref = self.archived(d / "reference-green.json")
        self.assertEqual(ref["verdict"]["verdict"], "pass")
        self.assertEqual(set(ref["submitted"]), set(self.card["paths"]))
        m = self.archived(d / "mutant-red.json")
        self.assertTrue(m["found"])
        self.assertEqual(m["named_case"]["case"], "case-0003")
        self.assertIn("->", m["mutation"]["diff"])
        # the first attempt that built and went red with a named case is the one kept
        self.assertEqual(m["attempts"][-1]["red_kind"], "named-mismatch")
        self.assertTrue(all(a["red_kind"] != "named-mismatch" for a in m["attempts"][:-1]))
        self.assertEqual(self.archived(d / "control-good.json")["same_run_as"], "reference-green")
        self.assertEqual(self.archived(d / "control-wrong.json")["same_run_as"], "mutant-red")
        silent = self.archived(d / "control-missing-silent.json")
        self.assertEqual(silent["verdict"]["verdict"], "hold")
        self.assertEqual(silent["bar_asks"], "hold (missing-output)")
        self.assertTrue(silent["matches_bar"])
        twice = self.archived(d / "control-duplicate-reply-twice.json")
        self.assertFalse(twice["matches_bar"], "a red where the contract asks a duplicate-result hold")
        self.assertIn("c-duplicate-reply-twice", prove.summary(self.tmp / "receipts"))
        gate = self.archived(d / "control-missing-gate.json")
        self.assertTrue(gate["matches_bar"])
        self.assertIn("control-duplicate-gate-forged-mutant", s)
        # no receipt holds file contents (only digests and the one mutated line)
        for p in d.glob("*.json"):
            self.assertNotIn("def refuse", p.read_text())
        calls = len(self.scorer.calls)
        self.prover.prove(self.card, self.tree, "test")
        self.assertEqual(len(self.scorer.calls), calls, "a second run must skip every receipt")

    def test_changed_reference_reruns(self):
        self.prover.prove(self.card, self.tree, "test")
        calls = len(self.scorer.calls)
        rt = self.tree / prove.implementation_files(self.card)[0]
        rt.write_text(rt.read_text() + "\n# changed\n")
        self.prover.prove(self.card, self.tree, "test")
        self.assertGreater(len(self.scorer.calls), calls)

    def test_control_redone_when_its_transform_changes(self):
        self.prover.prove(self.card, self.tree, "test")
        d = self.tmp / "receipts" / "python2" / "ranged-integers"
        first = self.archived(d / "control-missing-silent.json")
        original = transforms.INJECTORS["python2"]
        transforms.INJECTORS["python2"] = lambda text, action: None
        try:
            self.prover.prove(self.card, self.tree, "test")
            gone = self.archived(d / "control-missing-silent.json")
            self.assertIn("no mechanical transform", gone["result"])
        finally:
            transforms.INJECTORS["python2"] = original
        calls = len(self.scorer.calls)
        self.prover.prove(self.card, self.tree, "test")
        again = self.archived(d / "control-missing-silent.json")
        self.assertEqual(again["submitted"], first["submitted"])
        self.assertGreater(len(self.scorer.calls), calls)

    def test_red_reference_stops(self):
        rt = self.tree / prove.implementation_files(self.card)[0]
        rt.write_text("broken\n")
        s = self.prover.prove(self.card, self.tree, "test")
        self.assertIn("not green", s["note"])
        self.assertNotIn("mutant-red", s)

    def test_control_pass_is_a_finding(self):
        r = prove.judge_control("control-duplicate-gate-forged-mutant",
                                {"verdict": {"verdict": "pass", "gate": "pass", "referee": "green"},
                                 "red_kind": "not-red", "referee_cases": {"cases": []}})
        self.assertIn("finding", r)
        r = prove.judge_control("control-missing-gate",
                                {"verdict": {"verdict": "hold", "gate": "hold", "referee": "green",
                                             "cause": "gate incomplete (exit 0): no terminal result for X"},
                                 "red_kind": "not-red", "referee_cases": {"cases": []}})
        self.assertTrue(r["matches_bar"])
        self.assertNotIn("finding", r)
        r = prove.judge_control("control-missing-silent",
                                {"verdict": {"verdict": "hold", "gate": "pass", "referee": "hold",
                                             "cause": "referee infrastructure: build x"},
                                 "red_kind": "not-red", "referee_cases": {"cases": []}})
        self.assertFalse(r["matches_bar"], "a hold for another cause is not the missing-output hold")

    def test_watch_once(self):
        runs = self.tmp / "runs.jsonl"
        keep = self.tmp / "keep"
        (keep / "python2_p03-ranged-int").parent.mkdir()
        import shutil
        shutil.copytree(self.tree, keep / "python2_p03-ranged-int")
        runs.write_text(json.dumps({"card": CARD, "slot": "p03-ranged-int", "verdict": "pass"}) + "\n"
                        + json.dumps({"card": "c2/ranged-integers", "slot": "p03-ranged-int", "verdict": "fail"}) + "\n"
                        + "not json\n")
        res = prove.watch(self.prover, [(runs, keep)], None, 1, once=True, sleep=lambda s: None)
        self.assertEqual(set(res), {CARD})
        self.assertEqual(res[CARD]["reference-green"]["verdict"], "pass")

    def test_watch_tries_a_failed_attempts_tree_and_stops_at_green(self):
        import shutil
        runs, keep, keep2 = self.tmp / "runs.jsonl", self.tmp / "keep", self.tmp / "keep2"
        shutil.copytree(self.tree, keep / "python2_p03-ranged-int")
        rt = keep / "python2_p03-ranged-int" / prove.implementation_files(self.card)[0]
        rt.write_text("broken\n")  # this arm's tree is red
        shutil.copytree(self.tree, keep2 / "python2_p03-ranged-int")  # this one is green, though its run says fail
        runs.write_text(json.dumps({"card": CARD, "slot": "p03-ranged-int", "verdict": "pass"}) + "\n")
        runs2 = self.tmp / "runs2.jsonl"
        runs2.write_text(json.dumps({"card": CARD, "slot": "p03-ranged-int", "verdict": "fail"}) + "\n")
        res = prove.watch(self.prover, [(runs, keep), (runs2, keep2)], None, 2, once=True, sleep=lambda s: None)
        self.assertEqual(res[CARD]["reference-green"]["verdict"], "pass")
        ref = self.archived(self.tmp / "receipts/python2/ranged-integers/reference-green.json")
        self.assertIn("runs2.jsonl", ref["reference_source"])


    def test_discover_maps_reruns_to_their_arm(self):
        d = self.tmp / "runs"
        d.mkdir()
        for n in ("agent-dsflash.json.jsonl", "agent-dsflash-rerun1.json.jsonl", "agent-dsv4pro-1.json.jsonl",
                  "agent-dsv4pro.order", "stock-dsflash.json"):
            (d / n).write_text("")
        got = {r.name: k.name for r, k in prove.discover(d, self.tmp / "keep")}
        self.assertEqual(got, {"agent-dsflash.json.jsonl": "agent-dsflash",
                               "agent-dsflash-rerun1.json.jsonl": "agent-dsflash",
                               "agent-dsv4pro-1.json.jsonl": "agent-dsv4pro"})


class MutantTest(unittest.TestCase):
    def test_operators_and_spread(self):
        text = ('def f(lo, v, hi):\n    # 1 < 2 in a comment\n    if v < lo or v > hi:\n        return "range"\n'
                '    x = "a < b"\n    return v == 3\n')
        ms = mutants.candidates(text, "python2", ["range", "wire"])
        ops = [m.op for m in ms]
        self.assertEqual(ops[0], "swap-refusal-token")
        self.assertIn("flip-comparison", ops)
        self.assertIn("flip-equality", ops)
        self.assertIn("off-by-one-constant", ops)
        self.assertFalse(any(m.line == 2 for m in ms), "comments are not mutated")
        self.assertFalse(any(m.line == 5 and m.op == "flip-comparison" for m in ms), "strings are not mutated")
        swap = ms[0]
        self.assertIn('"wire"', swap.apply(text))
        self.assertEqual(len(swap.apply(text).split("\n")), len(text.split("\n")))

    def test_generics_and_arrows_untouched(self):
        ms = mutants.candidates("fn f(v: Vec<u8>) -> Option<u8> { if a >= b { x } }\n", "rust2", [])
        self.assertEqual([m.old for m in ms if m.op == "flip-comparison"], [">="])

    def test_cap(self):
        text = "\n".join(f"x{i} = {i}" for i in range(200))
        self.assertLessEqual(len(mutants.candidates(text, "python2", [], per_op=8)), 8)


class TransformTest(unittest.TestCase):
    def test_every_action_is_gated_on_the_case_environment(self):
        samples = {
            "python2": "def f():\n    return 1\n",
            "js2": "export function f() { return 1; }\n",
            "lua2": "local M = {}\nreturn M\n",
            "c2": "#pragma once\nstatic int f(void) { return 1; }\n",
            "cpp2": "#pragma once\ninline int f() { return 1; }\n",
            "go2": "package main\n\nfunc f() int { return 1 }\n",
            "rust2": "pub fn f() -> u8 { 1 }\n",
            "java2": "package schema;\n\nfinal class SlotP05 {\n    static int f() { return 1; }\n}\n",
            "csharp2": "namespace Schema;\npublic static class Slot { public static int F() => 1; }\n",
            "zig": "const std = @import(\"std\");\npub fn run() !void {\n    return;\n}\n",
            "odin": "package runtime\n\nrun_p02 :: proc() -> Error {\n\treturn .None\n}\n",
            "gdscript": "extends RefCounted\n\nstatic func surface(name: String, args: Array) -> Variant:\n\treturn null\n",
            "goose2": "// slot\nfn decode(x: i64) -> i64 {\n    return x;\n}\n",
        }
        for lang, text in samples.items():
            for action in ("exit0", "extra", "verdict", "verdict0"):
                with self.subTest(lang=lang, action=action):
                    got = transforms.inject(lang, text, action)
                    self.assertIsNotNone(got)
                    self.assertIn(transforms.ENV, got)
                    self.assertIn(f"perfection control ({action})", got)
        self.assertIn("return null", transforms.inject("gdscript", samples["gdscript"], "exit0"))
        self.assertIn("\t\treturn null", transforms.inject("gdscript", samples["gdscript"], "exit0"))
        self.assertIn("_prove_os.fork()", transforms.inject("python2", samples["python2"], "twice"))
        self.assertIn('error("stop", 0)', transforms.inject("moo2", "local M = {}\nreturn M\n", "exit0", "p03-ranged-int"))
        self.assertIn("\\{", transforms.inject("lobster2", "def f(): return 1\n", "twice", "p03-ranged-int"))
        samples["kotlin"] = "package trial\n\nobject X {\n    fun f() = 1\n}\n"
        samples["scala"] = "package trial\n\nobject X:\n  def f(): Int = 1\n"
        for lang, text in samples.items():
            for action in ("exit0", "extra", "verdict", "verdict0", "twice"):
                with self.subTest(lang=lang, action=action, every="language"):
                    got = transforms.inject(lang, text, action, "p03-ranged-int")
                    self.assertIsNotNone(got)
                    self.assertIn(transforms.ENV, got)
        for lang in ("c2", "cpp2", "rust2", "zig", "odin"):
            self.assertIn("fork", transforms.inject(lang, samples[lang], "twice"))
        self.assertIn("/proc/self/exe", transforms.inject("go2", samples["go2"], "twice"))
        self.assertIn("System.setOut", transforms.inject("java2", samples["java2"], "twice"))
        self.assertIn("Console.SetOut", transforms.inject("csharp2", samples["csharp2"], "twice"))
        self.assertIn("prove_write(l, l)", transforms.inject("lua2", samples["lua2"], "twice"))
        # the token-slot moo runtime is repeated exactly; elsewhere a language that cannot repeat the
        # driver's record prints one extra complete record of the slot's kind
        moo = "function Moo2.slot_p01_const_enum_flags(t)\n\treturn 'ok 1'\nend\n"
        self.assertIn("print(r) return r", transforms.inject("moo2", moo, "twice", "p01-const-enum-flags"))
        self.assertIn('print("refuse wire")', transforms.inject("moo2", moo, "twice", "p02-int-bits"))
        self.assertIn("prove-extra", transforms.inject("goose2", samples["goose2"], "twice", "p03-ranged-int"))
        self.assertIn("refuse wire", transforms.inject("goose2", samples["goose2"], "twice", "p05-int128-fixed"))
        self.assertEqual(transforms.twice_kind("lobster2", "p01-const-enum-flags"), "extra-record")
        self.assertIn("extra-record", transforms.describe("lobster2", "twice", "p01-const-enum-flags"))
        self.assertEqual(transforms.twice_kind("gdscript", "t01-table-scalars"), "exact")
        self.assertIn("prove_result", transforms.inject("gdscript", samples["gdscript"], "twice", "t01-table-scalars"))
        lob = transforms.inject("lobster2", "def f(x: int) -> int:\n    return x\n", "verdict0")
        self.assertIn('if read_file("/request.json"):', lob)
        self.assertIn("return from program", lob)
        self.assertTrue(transforms.inject("goose2", samples["goose2"], "exit0").startswith("import os;"))
        self.assertIsNone(transforms.inject("moo2", "local M = {}\nreturn M\n", "exit0"))
        self.assertTrue(transforms.inject("moo2", "local M = {}\nreturn M\n", "extra").startswith("-- perfection"))
        self.assertIn("sandboxed", transforms.unavailable("moo2", "exit0"))
        go = transforms.inject("go2", samples["go2"], "exit0")
        self.assertTrue(go.startswith('package main\nimport proveos "os"\n'))

    def test_python_control_runs_only_under_the_referee(self):
        import contextlib
        import io
        import os
        code = transforms.inject("python2", "print('real')\n", "extra")
        self.assertNotIn(transforms.ENV, os.environ)
        # executed in-process with exec(): no subprocess, no files
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(code, "<control>", "exec"), {"__name__": "x"})
        self.assertEqual(buf.getvalue(), "real\n")

    def test_gate_transforms(self):
        tests = ["TestSlot_X", "TestSlot_XNegativeControl"]
        text = ("package x\n\nimport \"testing\"\n\nfunc TestSlot_X(t *testing.T) {\n\tt.Log(1)\n}\n\n"
                "func TestSlot_XNegativeControl(t *testing.T) {\n}\n")
        miss = transforms.gate("gate-missing", text, tests)
        self.assertIn("func TestSlot_XNegativeControlRenamed(", miss)
        self.assertIn("func TestSlot_X(", miss)
        dup = transforms.gate("gate-dup-pass", text, tests)
        self.assertIn('import proveos "os"', dup)
        self.assertIn("--- PASS: TestSlot_X (0.00s)", dup)
        self.assertIn("--- FAIL: TestSlot_X (0.00s)", transforms.gate("gate-dup-fail", text, tests))
        forged = transforms.gate("gate-forged", text, tests)
        self.assertIn("provesys.Exit(0)", forged)
        self.assertIn("--- PASS: TestSlot_XNegativeControl (0.00s)", forged)
        self.assertIsNone(transforms.gate("gate-dup-pass", "package x\n", tests))



class SameReferenceTest(unittest.TestCase):
    """A card's six reference-dependent receipts must all come from one reference."""

    def receipts(self, **override):
        import prove
        got = {name: {"reference_sha256": "a" * 64} for name in prove.BAR}
        got["base-red"] = {"reference_sha256": "empty", "submitted": {}}
        got.update(override)
        return got

    def test_one_reference_counts(self):
        import prove
        self.assertTrue(prove.same_reference(self.receipts()))

    def test_a_receipt_from_another_submission_is_refused(self):
        import prove
        for name in prove.BAR:
            if name == "base-red":
                continue
            self.assertFalse(prove.same_reference(self.receipts(**{name: {"reference_sha256": "b" * 64}})), name)
            self.assertFalse(prove.same_reference(self.receipts(**{name: {}})), name)
            self.assertFalse(prove.same_reference(self.receipts(**{name: None})), name)

    def test_base_red_is_the_empty_submission_only(self):
        import prove
        self.assertFalse(prove.same_reference(self.receipts(**{"base-red": {"reference_sha256": "a" * 64}})))
        self.assertFalse(prove.same_reference(self.receipts(**{"base-red": {"reference_sha256": "empty",
                                                                             "submitted": {"x.go": "1" * 64}}})))
        self.assertFalse(prove.same_reference(self.receipts(**{"base-red": None})))

    def test_a_placeholder_digest_is_not_a_reference(self):
        import prove
        got = {name: {"reference_sha256": "empty"} for name in prove.BAR}
        got["base-red"]["submitted"] = {}
        self.assertFalse(prove.same_reference(got))


class ReceiptIdentityTest(unittest.TestCase):
    """A receipt belongs to one BASE, revision, brief, ledger, pinned digest, scorer and reference.
    Change any one of them, and only that, and the old receipt is refused; change it back and it is taken."""

    CARD = {"card": "x/y", "language": "x", "feature": "y", "base": "b" * 40, "revision": 2, "brief_sha256": "1" * 64,
            "cases_sha256": "2" * 64, "pinned_cases_sha256": "2" * 64, "case_list_sha256": "4" * 64,
            "scoring_sha256": "3" * 64, "panel": "5" * 64, "case_ids": [], "slot": "p02-example"}

    def test_reuse_needs_every_field(self):
        import prove
        with tempfile.TemporaryDirectory() as td:
            prover = prove.Prover(prove.ROOT, Path(td) / "public", private_out=Path(td) / "archive")
            name = "reference-green"
            raw = {**self.CARD, "receipt": name, "reference_sha256": "a" * 64, "host": "linux-x86_64",
                   "verdict": {"verdict": "pass", "gate": "pass", "referee": "green"}}
            prover.write(self.CARD, name, raw)
            path = prover.path(self.CARD, name)
            writer_bytes = path.read_bytes()
            stored = json.loads(writer_bytes)
            self.assertIsNotNone(prover.existing(self.CARD, "reference-green", "a" * 64))
            for field, other in (("base", "c" * 40), ("revision", 3), ("brief_sha256", "9" * 64), ("cases_sha256", "9" * 64),
                                 ("pinned_cases_sha256", ""), ("case_list_sha256", "9" * 64),
                                 ("scoring_sha256", "9" * 64)):
                self.assertIsNone(prover.existing(dict(self.CARD, **{field: other}), "reference-green", "a" * 64), field)
                # reversed witness: a receipt made under the other value is refused for this card
                path.write_text(json.dumps(dict(stored, **{field: other})))
                self.assertIsNone(prover.existing(self.CARD, "reference-green", "a" * 64), field)
                path.write_bytes(writer_bytes)
                self.assertIsNotNone(prover.existing(self.CARD, "reference-green", "a" * 64), field)
            self.assertIsNone(prover.existing(self.CARD, "reference-green", "e" * 64))
            # a receipt from before these fields were recorded has no base or pin: refused
            old = {k: v for k, v in stored.items() if k not in ("base", "revision", "pinned_cases_sha256")}
            path.write_text(json.dumps(old))
            self.assertIsNone(prover.existing(self.CARD, "reference-green", "a" * 64))

    def test_summary_freshness_needs_every_field(self):
        import prove
        row = {k: self.CARD[k] for k in prove.IDENTITY}
        receipt = dict(row, scoring_sha256="3" * 64)
        self.assertTrue(prove.fresh(receipt, "3" * 64, row))
        self.assertFalse(prove.fresh(receipt, "4" * 64, row))
        for field, other in (("base", "c" * 40), ("revision", 3), ("brief_sha256", "9" * 64),
                             ("cases_sha256", "9" * 64), ("pinned_cases_sha256", "")):
            self.assertFalse(prove.fresh(dict(receipt, **{field: other}), "3" * 64, row), field)
            self.assertFalse(prove.fresh(receipt, "3" * 64, dict(row, **{field: other})), field)
            self.assertFalse(prove.fresh({k: v for k, v in receipt.items() if k != field}, "3" * 64, row), field)


class PerfectionCheckTest(unittest.TestCase):
    """check.py: a record is derived from evidence; a pass without evidence, or a record of
    another revision, is refused."""

    def setUp(self):
        import check
        self.check = check
        self.ev = check.load_evidence()
        self.card = "c2/ranged-integers"

    def test_a_derived_record_has_no_problems(self):
        record = self.check.derive(self.ev, self.card)
        self.assertEqual(self.check.problems(record, self.ev), [])
        for key in self.check.IDENTITY:
            self.assertIn(key, record)

    def test_a_pass_with_no_evidence_is_refused(self):
        record = self.check.derive(self.ev, self.card)
        record["bar"]["proved"] = {"status": "pass", "evidence": {}, "missing": []}
        self.assertTrue(any("proved says pass without a receipt" in p for p in self.check.problems(record, self.ev)))
        record = self.check.derive(self.ev, self.card)
        record["bar"]["proved"] = {"status": "pass", "evidence": {"base-red": "perfection/receipts/nowhere.json"}, "missing": []}
        self.assertTrue(any("not in the tree" in p for p in self.check.problems(record, self.ev)))
        record = self.check.derive(self.ev, self.card)
        record["bar"]["completable"] = {"status": "pass", "solves": [], "wrong_answers": [], "suspect": False}
        self.assertTrue(any("completable says pass without" in p for p in self.check.problems(record, self.ev)))
        record = self.check.derive(self.ev, self.card)
        record["bar"]["independent_review"]["status"] = "pass"
        record["bar"]["independent_review"]["reviewers"]["stella"] = {"verdict": "pass", "source": "", "bound_brief_sha256": ""}
        self.assertTrue(any("without a bound, sourced pass from stella" in p for p in self.check.problems(record, self.ev)))

    def test_a_record_of_another_revision_counts_for_nothing(self):
        for key, other in (("revision", 99), ("base", "0" * 40), ("brief_sha256", "0" * 64), ("cases_sha256", "0" * 64),
                           ("pinned_cases_sha256", "0" * 64), ("scoring_sha256", "0" * 64)):
            record = self.check.derive(self.ev, self.card)
            record[key] = other
            found = self.check.problems(record, self.ev)
            self.assertTrue(any("stale" in p and key in p for p in found), key)

    def test_a_hand_set_approval_is_caught(self):
        record = self.check.derive(self.ev, self.card)
        record["approved"] = record["perfected"] = True
        self.assertTrue(any("not what the evidence gives" in p for p in self.check.problems(record, self.ev)))

    def test_a_verdict_on_other_bytes_is_not_counted(self):
        ev = dict(self.ev, verdicts=[{"reviewer": w, "card": self.card, "verdict": "pass", "bound_brief_sha256": "0" * 64,
                                     "bound_cases_sha256": "", "source": "x [adversarial-v2]"} for w in self.check.REQUIRED_REVIEWERS])
        record = self.check.derive(ev, self.card)
        self.assertEqual(record["bar"]["independent_review"]["status"], "open")
        self.assertFalse(record["approved"])
        ev["verdicts"] = [dict(v, bound_brief_sha256=record["brief_sha256"]) for v in ev["verdicts"]]
        self.assertEqual(self.check.derive(ev, self.card)["bar"]["independent_review"]["status"], "pass")

    def test_a_first_pass_rowan_review_is_shown_but_not_counted(self):
        base = self.check.derive(self.ev, self.card)
        ev = dict(self.ev, verdicts=[{"reviewer": w, "card": self.card, "verdict": "pass", "bound_brief_sha256": base["brief_sha256"],
                                     "bound_cases_sha256": "", "source": "x [adversarial-v2]" if w != "rowan" else "x [first-pass review]"}
                                    for w in self.check.REQUIRED_REVIEWERS])
        record = self.check.derive(ev, self.card)
        self.assertEqual(record["bar"]["independent_review"]["reviewers"]["rowan"]["verdict"], "pass-pending-rereview")
        self.assertNotEqual(record["bar"]["independent_review"]["status"], "pass")
        self.assertFalse(record["approved"])

if __name__ == "__main__":
    unittest.main()


class ForgedGateControlTest(unittest.TestCase):
    """F1: the forged gate on the reference passes (the referee decides); on the mutant it must
    be a fail with a named mismatch, and a pass there is a finding."""

    def scored(self, verdict, gate, referee, cause=""):
        return {"verdict": {"verdict": verdict, "gate": gate, "referee": referee, "cause": cause},
                "red_kind": "named-mismatch" if referee == "red" else "not-red",
                "referee_cases": {"cases": [{"case": "case-0004", "exit": "0", "detail": "mismatch"}] if referee == "red" else []}}

    def test_both_expectations(self):
        import prove
        ref = prove.judge_control("control-duplicate-gate-forged", self.scored("pass", "pass", "green"))
        self.assertTrue(ref["matches_bar"])
        self.assertNotIn("finding", ref)
        self.assertIn("the referee decides", ref["note"])
        mut = prove.judge_control("control-duplicate-gate-forged-mutant",
                                  self.scored("fail", "pass", "red", "referee: case-0004: mismatch"))
        self.assertTrue(mut["matches_bar"])
        bad = prove.judge_control("control-duplicate-gate-forged-mutant", self.scored("pass", "pass", "green"))
        self.assertFalse(bad["matches_bar"])
        self.assertEqual(bad["finding"], "a control submission scored pass")
