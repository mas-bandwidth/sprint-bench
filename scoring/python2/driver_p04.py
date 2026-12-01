#!/usr/bin/env python3
"""Trial driver for python2 p04-floats-compressed, spoken under tools/line_bridge.py.

python3 -B driver.py SLOT_FILE decode float32|float64 HEX
python3 -B driver.py SLOT_FILE encode float32|float64 IEEEBITSHEX
python3 -B driver.py SLOT_FILE decode compressed_float MIN MAX RESOLUTION HEX
python3 -B driver.py SLOT_FILE encode compressed_float MIN MAX RESOLUTION STEP
(the same tokens also arrive as one line on stdin). Prints one line:
"ok ..." or "refuse <reason>". Any other outcome exits nonzero.
"""
import importlib.machinery
import importlib.util
import math
import re
import sys

DEC = re.compile(r"(0|[1-9][0-9]*)\Z")
HEX = re.compile(r"(-|(?:[0-9a-f]{2})+)\Z")
NUM = re.compile(r"-?[0-9]+(\.[0-9]+)?([eE][-+]?[0-9]+)?\Z")
REASONS = ("non_finite_float", "value_out_of_range", "past_end", "nonzero_padding", "trailing_data")


def fail():
    raise SystemExit(1)


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def load(path):
    loader = importlib.machinery.SourceFileLoader("slot_p04", path)
    spec = importlib.util.spec_from_loader("slot_p04", loader)
    if spec is None:
        fail()
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def call(mod, name, *args):
    fn = getattr(mod, name, None)
    if not callable(fn):
        fail()
    try:
        return fn(*args)
    except SystemExit:
        raise
    except Exception:
        fail()


def refusal(got):
    if isinstance(got, tuple) and len(got) == 1 and got[0] in REASONS:
        return "refuse " + got[0]
    return None


def hexbytes(tok):
    if not HEX.match(tok):
        fail()
    return b"" if tok == "-" else bytes.fromhex(tok)


def number(tok):
    if not NUM.match(tok):
        fail()
    v = float(tok)
    if not math.isfinite(v):
        fail()
    return v


def encoded(got):
    r = refusal(got)
    if r:
        return r
    if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "ok"
            and isinstance(got[1], str) and re.fullmatch(r"(?:[0-9a-f]{2})*", got[1])
            and is_int(got[2]) and got[2] >= 0):
        fail()
    return "ok %d %s" % (got[2], got[1] or "-")


def main(argv):
    if len(argv) < 5:
        fail()
    mod = load(argv[1])
    line = sys.stdin.readline()
    if line.rstrip("\r\n") != " ".join(argv[2:]):
        fail()
    op, layout = argv[2], argv[3]
    if layout in ("float32", "float64"):
        if len(argv) != 5:
            fail()
        width = 32 if layout == "float32" else 64
        if op == "decode":
            got = call(mod, "decode_float", width, hexbytes(argv[4]))
            r = refusal(got)
            if r:
                return r
            if not (isinstance(got, tuple) and len(got) == 2 and got[0] == "ok"
                    and is_int(got[1]) and 0 <= got[1] < (1 << width)):
                fail()
            return "ok " + ("%08x" if width == 32 else "%016x") % got[1]
        if op == "encode":
            tok = argv[4]
            if not re.fullmatch("[0-9a-f]{%d}" % (width // 4), tok):
                fail()
            return encoded(call(mod, "encode_float", width, int(tok, 16)))
        fail()
    if layout == "compressed_float":
        if len(argv) != 8:
            fail()
        lo, hi, res = number(argv[4]), number(argv[5]), number(argv[6])
        if op == "decode":
            got = call(mod, "decode_compressed", lo, hi, res, hexbytes(argv[7]))
            r = refusal(got)
            if r:
                return r
            if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "ok"
                    and is_int(got[1]) and got[1] >= 0 and is_int(got[2]) and got[2] >= 0):
                fail()
            return "ok %d %d" % (got[2], got[1])
        if op == "encode":
            if not DEC.match(argv[7]):
                fail()
            return encoded(call(mod, "encode_compressed", lo, hi, res, int(argv[7])))
        fail()
    fail()


if __name__ == "__main__":
    sys.stdout.write(main(sys.argv) + "\n")
