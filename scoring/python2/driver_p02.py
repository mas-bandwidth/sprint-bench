#!/usr/bin/env python3
"""Trial driver for python2 p02-int-bits, spoken under tools/line_bridge.py.

python3 -B driver.py SLOT_FILE decode WIDTHS HEX
python3 -B driver.py SLOT_FILE encode WIDTHS V1,V2,...,Vn
(the same tokens also arrive as one line on stdin). Prints one line:
"ok ..." or "refuse <reason>". Any other outcome exits nonzero.
"""
import importlib.machinery
import importlib.util
import re
import sys

DEC = re.compile(r"(0|[1-9][0-9]*)\Z")
HEX = re.compile(r"(-|(?:[0-9a-f]{2})+)\Z")
WIRE = ("past_end", "nonzero_padding", "trailing_data")


def fail():
    raise SystemExit(1)


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def load(path):
    loader = importlib.machinery.SourceFileLoader("slot_p02", path)
    spec = importlib.util.spec_from_loader("slot_p02", loader)
    if spec is None:
        fail()
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def call(fn, *args):
    try:
        return fn(*args)
    except SystemExit:
        raise
    except Exception:
        fail()


def main(argv):
    if len(argv) != 5:
        fail()
    mod = load(argv[1])
    op, widths_tok, data = argv[2], argv[3], argv[4]
    line = sys.stdin.readline()
    if line.rstrip("\r\n") != " ".join(argv[2:]):
        fail()
    widths = widths_tok.split(",")
    if not widths or not all(DEC.match(w) for w in widths):
        fail()
    widths = [int(w) for w in widths]
    if any(w < 1 or w > 64 for w in widths):
        fail()
    if op == "decode":
        fn = getattr(mod, "decode", None)
        if not callable(fn) or not HEX.match(data):
            fail()
        raw = b"" if data == "-" else bytes.fromhex(data)
        got = call(fn, list(widths), raw)
        if isinstance(got, tuple) and len(got) == 1 and got[0] in WIRE:
            return "refuse " + got[0]
        if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "ok"
                and isinstance(got[1], list) and len(got[1]) == len(widths)
                and all(is_int(v) and v >= 0 for v in got[1]) and is_int(got[2])):
            fail()
        return "ok " + " ".join("%d" % v for v in got[1])
    if op == "encode":
        fn = getattr(mod, "encode", None)
        if not callable(fn):
            fail()
        values = data.split(",")
        if len(values) != len(widths) or not all(DEC.match(v) for v in values):
            fail()
        values = [int(v) for v in values]
        got = call(fn, list(widths), values)
        if got == ("value_out_of_range",):
            return "refuse value_out_of_range"
        if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "ok"
                and isinstance(got[1], str) and re.fullmatch(r"(?:[0-9a-f]{2})*", got[1])
                and is_int(got[2]) and got[2] >= 0):
            fail()
        return "ok %d %s" % (got[2], got[1] or "-")
    fail()


if __name__ == "__main__":
    sys.stdout.write(main(sys.argv) + "\n")
