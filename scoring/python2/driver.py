#!/usr/bin/env python3
import importlib.machinery
import importlib.util
import json
import sys

def loads(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError("duplicate")
            out[key] = value
        return out
    def finite(token):
        raise ValueError("nonfinite")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=finite)

def fail():
    raise SystemExit(1)

def main():
    if len(sys.argv) != 2:
        fail()
    loader = importlib.machinery.SourceFileLoader("slot_p03", sys.argv[1])
    spec = importlib.util.spec_from_loader("slot_p03", loader)
    if spec is None:
        fail()
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    encode = getattr(mod, "encode", None)
    decode = getattr(mod, "decode", None)
    if not callable(encode) or not callable(decode):
        fail()
    raw = sys.stdin.buffer.read()
    if not raw.endswith(b"\n") or raw.count(b"\n") != 1:
        fail()
    try:
        req = loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, ValueError, RecursionError):
        fail()
    if not isinstance(req, dict) or set(req) != {"v", "slot", "op", "params", "input"}:
        fail()
    if req["v"] != 1 or req["slot"] != "p03-ranged-int":
        fail()
    params, data = req["params"], req["input"]
    if not isinstance(params, dict) or set(params) != {"min", "max"}:
        fail()
    if not isinstance(data, dict):
        fail()
    if not isinstance(params["min"], str) or not isinstance(params["max"], str):
        fail()
    try:
        lo = int(params["min"]); hi = int(params["max"])
    except ValueError:
        fail()
    op = req["op"]
    if op == "decode":
        if set(data) != {"bytes"} or not isinstance(data["bytes"], str):
            fail()
        hx = data["bytes"]
        if len(hx) % 2 or any(c not in "0123456789abcdefABCDEF" for c in hx):
            sys.stdout.write('{"ok":false,"reason":"wire"}\n'); return
        try:
            got = decode(lo, hi, bytes.fromhex(hx))
        except SystemExit:
            raise
        except Exception:
            fail()
        if got == ("wire",):
            sys.stdout.write('{"ok":false,"reason":"wire"}\n'); return
        if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "ok" and isinstance(got[1], int) and not isinstance(got[1], bool) and isinstance(got[2], int) and not isinstance(got[2], bool)):
            fail()
        sys.stdout.write('{"ok":true,"value":{"integer":"%d","bits":%d}}\n' % (got[1], got[2])); return
    if op == "encode":
        if set(data) != {"integer"} or not isinstance(data["integer"], str):
            fail()
        try:
            value = int(data["integer"])
        except ValueError:
            sys.stdout.write('{"ok":false,"reason":"range"}\n'); return
        try:
            got = encode(lo, hi, value)
        except SystemExit:
            raise
        except Exception:
            fail()
        if got == ("range",):
            sys.stdout.write('{"ok":false,"reason":"range"}\n'); return
        if not (isinstance(got, tuple) and len(got) == 3 and got[0] == "ok" and isinstance(got[1], str) and isinstance(got[2], int) and not isinstance(got[2], bool)):
            fail()
        sys.stdout.write('{"ok":true,"value":{"bytes":"%s","bits":%d}}\n' % (got[1], got[2])); return
    fail()

if __name__ == "__main__":
    main()
