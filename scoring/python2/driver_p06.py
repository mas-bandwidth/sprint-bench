#!/usr/bin/env python3
"""Trial driver for python2 p06-strings-bytes, spoken under tools/line_bridge.py.

python3 -B driver.py SLOT_FILE decode string|bytes MAX PACKETHEX
python3 -B driver.py SLOT_FILE encode string|bytes MAX PAYLOADHEX
(the same tokens also arrive as one line on stdin). Prints one line:
"ok BITS HEX" or "refuse <reason>". Any other outcome exits nonzero.
"""
import importlib.machinery
import importlib.util
import re
import sys

DEC = re.compile(r"(0|[1-9][0-9]*)\Z")
HEX = re.compile(r"(-|(?:[0-9a-f]{2})+)\Z")
REASONS = ("embedded_nul", "invalid_utf8", "value_out_of_range", "past_end", "nonzero_padding", "trailing_data")


def fail():
    raise SystemExit(1)


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def load(path):
    loader = importlib.machinery.SourceFileLoader("slot_p06", path)
    spec = importlib.util.spec_from_loader("slot_p06", loader)
    if spec is None:
        fail()
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def main(argv):
    if len(argv) != 6:
        fail()
    mod = load(argv[1])
    line = sys.stdin.readline()
    if line.rstrip("\r\n") != " ".join(argv[2:]):
        fail()
    op, layout, cap, data = argv[2:6]
    if layout not in ("string", "bytes") or not DEC.match(cap) or not HEX.match(data):
        fail()
    if op not in ("decode", "encode"):
        fail()
    fn = getattr(mod, op, None)
    if not callable(fn):
        fail()
    raw = b"" if data == "-" else bytes.fromhex(data)
    try:
        got = fn(layout, int(cap), raw)
    except SystemExit:
        raise
    except Exception:
        fail()
    if isinstance(got, tuple) and len(got) == 1 and got[0] in REASONS:
        if op == "encode" and got[0] in ("past_end", "nonzero_padding", "trailing_data"):
            fail()
        if layout == "bytes" and got[0] in ("embedded_nul", "invalid_utf8"):
            fail()
        return "refuse " + got[0]
    if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "ok" and is_int(got[2]) and got[2] >= 0):
        fail()
    if op == "decode":
        if not isinstance(got[1], bytes):
            fail()
        return "ok %d %s" % (got[2], got[1].hex() or "-")
    if not (isinstance(got[1], str) and re.fullmatch(r"(?:[0-9a-f]{2})*", got[1])):
        fail()
    return "ok %d %s" % (got[2], got[1] or "-")


if __name__ == "__main__":
    sys.stdout.write(main(sys.argv) + "\n")
