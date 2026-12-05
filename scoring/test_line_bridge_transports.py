"""The card-scoped transports of the one shared tools/line_bridge.py.

Several card revisions each extended the bridge on their own branch to tell refusals
apart or to observe more of the candidate's answer. They are folded into one bridge
here; each is selected only by a field its own ledger rows carry, and a row without
it is translated exactly as before. Pure function calls plus one run of the real
bridge over a stand-in shell driver: no real time, sockets or network.
"""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import line_bridge as lb  # noqa: E402


def req(slot, op, params, data):
    return {"v": 1, "slot": slot, "op": op, "params": params, "input": data}


P07 = "p07-packet-arrays"
P04 = "p04-floats-compressed"
T01 = "t01-table-scalars"
T04 = "t04-table-strings-bytes"
T01_ROOT = {"unit": "t01pilot", "root": "Pilot"}
T04_ROOT = {"unit": "t04pilot", "root": "Note"}


class GoP07TemplateTest(unittest.TestCase):
    PARAMS = {"element": {"kind": "uint16"}, "min": "0", "max": "2", "surface": "template"}

    def test_template_rows_end_their_token_line_with_template(self):
        r = req(P07, "decode", self.PARAMS, {"bytes": "0100"})
        self.assertEqual(lb.tokens(P07, r), ["decode", "counted", "0", "2", "0100", "template"])
        plain = req(P07, "decode", {k: v for k, v in self.PARAMS.items() if k != "surface"}, {"bytes": "0100"})
        self.assertEqual(lb.tokens(P07, plain), ["decode", "counted", "0", "2", "0100"])

    def test_template_refusals_are_graded_as_named(self):
        dec = req(P07, "decode", self.PARAMS, {"bytes": "0100"})
        enc = req(P07, "encode", self.PARAMS, {"values": ["1"]})
        for reason in lb.P07_TEMPLATE_READ:
            self.assertEqual(lb.answer(P07, dec, "refuse " + reason), {"ok": False, "reason": reason})
        for reason in lb.P07_TEMPLATE_WRITE:
            self.assertEqual(lb.answer(P07, enc, "refuse " + reason), {"ok": False, "reason": reason})
        # a write-side name on a read is not one of the template's answers
        with self.assertRaises(ValueError):
            lb.answer(P07, dec, "refuse writer_modified_on_refusal")
        # and the ordinary mapping is unchanged
        self.assertEqual(lb.answer(P07, dec, "refuse past_end"), {"ok": False, "reason": "wire"})

    def test_native_reason_rows_keep_the_three_wire_faults_apart(self):
        dec = req(P07, "decode", {"element": {"kind": "uint16"}, "count": "1", "native_reason": True}, {"bytes": "01"})
        for reason in lb.P07_NATIVE:
            self.assertEqual(lb.answer(P07, dec, "refuse " + reason), {"ok": False, "reason": reason})
        with self.assertRaises(ValueError):
            lb.answer(P07, dec, "refuse wire")


class JsP04ProbeTest(unittest.TestCase):
    PROBE = {"layout": "compressed_probe", "native_reason": True}

    def test_compressed_probe_is_translated_both_ways(self):
        dec = req(P04, "decode", self.PROBE, {"bytes": "e8439c"})
        enc = req(P04, "encode", self.PROBE, {"boundary": "1000", "offset": "10000"})
        self.assertEqual(lb.tokens(P04, dec), ["decode", "compressed_probe", "e8439c"])
        self.assertEqual(lb.tokens(P04, enc), ["encode", "compressed_probe", "1000", "10000"])
        self.assertEqual(lb.answer(P04, dec, "ok 24 1000 10000"),
                         {"ok": True, "value": {"boundary": "1000", "offset": "10000", "bits": 24}})
        self.assertEqual(lb.answer(P04, enc, "ok 24 e8439c"), {"ok": True, "value": {"bytes": "e8439c", "bits": 24}})
        with self.assertRaises(ValueError):
            lb.answer(P04, dec, "ok 24 1000")

    def test_native_reason_is_kept_and_unknown_names_are_malformed(self):
        dec = req(P04, "decode", self.PROBE, {"bytes": "e8"})
        for reason in lb.P04_NATIVE:
            self.assertEqual(lb.answer(P04, dec, "refuse " + reason), {"ok": False, "reason": reason})
        with self.assertRaises(ValueError):
            lb.answer(P04, dec, "refuse compressed_above_steps")
        plain = req(P04, "decode", {"layout": "float32"}, {"bytes": "00"})
        self.assertEqual(lb.answer(P04, plain, "refuse past_end"), {"ok": False, "reason": "wire"})

    def test_encode_width_is_the_reported_integer(self):
        enc = req(P04, "encode", {"layout": "float32"}, {"bits": "3f800000"})
        self.assertEqual(lb.answer(P04, enc, "ok -1 0000803f"), {"ok": True, "value": {"bytes": "0000803f", "bits": -1}})
        with self.assertRaises(ValueError):
            lb.answer(P04, enc, "ok 032 0000803f")


class CppP02InitialBufferTest(unittest.TestCase):
    def params(self, **extra):
        return {"schema": {"fields": [{"name": "a", "width": 4, "kind": "uint"}]}, "native_abi": True,
                "capacity": 2, **extra}

    def test_the_caller_owned_buffer_goes_in_and_comes_back(self):
        r = req("p02-int-bits", "encode", self.params(initial_buffer="abcd"), {"a": "5"})
        self.assertEqual(lb.tokens("p02-int-bits", r), ["encode-abi", "4", "5", "2", "abcd"])
        self.assertEqual(lb.answer("p02-int-bits", r, "ok 0 4 1 50 50cd"),
                         {"ok": True, "value": {"status": 0, "bits": 4, "nout": 1, "bytes": "50", "buffer": "50cd"}})
        with self.assertRaises(ValueError):
            lb.answer("p02-int-bits", r, "ok 0 4 1 50")

    def test_without_it_the_abi_line_is_unchanged(self):
        r = req("p02-int-bits", "encode", self.params(), {"a": "5"})
        self.assertEqual(lb.tokens("p02-int-bits", r), ["encode-abi", "4", "5", "2"])
        self.assertEqual(lb.answer("p02-int-bits", r, "ok 0 4 1 50"),
                         {"ok": True, "value": {"status": 0, "bits": 4, "nout": 1, "bytes": "50"}})


class TableTransportsTest(unittest.TestCase):
    def test_goose_t04_module_load(self):
        r = req(T04, "decode", dict(T04_ROOT, goose_load="module"), {"bytes": "00"})
        self.assertEqual(lb.tokens(T04, r), ["@module", "decode", "Note", "00"])

    def test_lobster_t01_full_vector(self):
        r = req(T01, "decode", dict(T01_ROOT, lobster_native_result=True), {"bytes": "00"})
        self.assertEqual(lb.tokens(T01, r), ["decode-result", "Pilot", "00"])
        self.assertEqual(lb.answer(T01, r, "ok 8 1 -2"), {"ok": True, "value": {"bits": 8, "values": ["1", "-2"]}})
        with self.assertRaises(ValueError):
            lb.answer(T01, r, "ok 8 x")

    def test_rust_t01_decode_bits_and_slot_marker(self):
        r = req(T01, "decode", dict(T01_ROOT, rust_decode_bits=True), {"bytes": "00"})
        self.assertEqual(lb.tokens(T01, r), ["decode-bits", "Pilot", "00"])
        self.assertEqual(lb.answer(T01, r, "ok alpha=1 beta=2 gamma=3 delta=4 16"),
                         {"ok": True, "value": {"alpha": 1, "beta": 2, "gamma": "3", "delta": 4, "bits": 16}})
        marker = req(T01, "rust-slot-marker", {}, {})
        self.assertEqual(lb.tokens(T01, marker), ["rust-slot-marker"])
        self.assertEqual(lb.answer(T01, marker, "ok " + "t01".encode().hex()), {"ok": True, "value": {"slot": "t01"}})
        with self.assertRaises(ValueError):
            lb.tokens("p01-const-enum-flags", dict(marker, slot="p01-const-enum-flags"))

    def test_lobster_t04_returned_bits(self):
        r = req(T04, "encode", dict(T04_ROOT, lobster_return_bits=True),
                {"title": "a", "payload": "", "seq": 1})
        self.assertEqual(lb.tokens(T04, r), ["encode", "Note", "title=s:61", "payload=b:", "seq=1"])
        self.assertEqual(lb.answer(T04, r, "ok 7 0a"), {"ok": True, "value": {"bytes": "0a", "bits": 7}})
        d = dict(r, op="decode", input={"bytes": "0a"})
        self.assertEqual(lb.answer(T04, d, "ok title=s:61 payload=b: seq=1 40"),
                         {"ok": True, "value": {"title": "a", "payload": "", "seq": 1, "bits": 40}})

    def test_text_that_is_not_utf8_reaches_the_writer(self):
        r = req(T04, "encode", T04_ROOT, {"title": "a\udcff", "payload": "", "seq": 0})
        self.assertIn("title=s:61ff", lb.tokens(T04, r))

    def test_python_p08_reserved_tag_reaches_the_writer(self):
        r = req("p08-packet-structs-unions", "encode", {"layout": "HoldsUneven"},
                {"lead": "1", "u": {"tag": "3"}, "tail": "2"})
        self.assertEqual(lb.tokens("p08-packet-structs-unions", r), ["encode", "HoldsUneven", "1", "3", "0", "2"])


class ObserveBitsRunnerFlagTest(unittest.TestCase):
    """--observe-bits (rust2 t04), through the real bridge over a stand-in driver."""

    def run_bridge(self, flag, reply, request):
        with tempfile.TemporaryDirectory() as td:
            driver = Path(td) / "driver"
            driver.write_text(f"#!/bin/sh\necho '{reply}'\n")
            driver.chmod(stat.S_IRWXU)
            argv = [sys.executable, "-I", str(ROOT / "tools/line_bridge.py"), T04, *flag, str(driver)]
            done = subprocess.run(argv, input=json.dumps(request).encode(), capture_output=True,
                                  env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")})
        return done.returncode, done.stdout

    def test_decode_reply_carries_its_bit_count(self):
        r = req(T04, "decode", T04_ROOT, {"bytes": "0a"})
        status, out = self.run_bridge(["--observe-bits"], "ok title=s:61 payload=b: seq=1 bits=40", r)
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(out), {"ok": True, "value": {"bits": 40, "title": "a", "payload": "", "seq": 1}})
        # without the flag that reply is malformed (96), as before
        self.assertEqual(self.run_bridge([], "ok title=s:61 payload=b: seq=1 bits=40", r)[0], 96)

    def test_encode_width_is_graded_as_reported(self):
        r = req(T04, "encode", T04_ROOT, {"title": "a", "payload": "", "seq": 1})
        status, out = self.run_bridge(["--observe-bits"], "ok 7 0a", r)
        self.assertEqual((status, json.loads(out)), (0, {"ok": True, "value": {"bytes": "0a", "bits": 7}}))

    def test_the_flag_belongs_to_t04_only(self):
        with tempfile.TemporaryDirectory() as td:
            done = subprocess.run([sys.executable, "-I", str(ROOT / "tools/line_bridge.py"), T01, "--observe-bits",
                                   "/bin/true"], input=b"{}", capture_output=True,
                                  env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")}, cwd=td)
        self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()
