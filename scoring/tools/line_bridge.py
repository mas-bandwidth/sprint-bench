"""Public line transport for the *2 packet slots p02, p04 and p06.

Runs inside the case wall:  python3 -I line_bridge.py SLOT RUNNER [ARGS...] < request.json

It turns the one JSON request into a line of space-separated tokens, runs
RUNNER ARGS... TOKENS... with the same line (plus a newline) on stdin, reads
exactly one line back, and prints the JSON record. The language driver only
ever sees tokens. An empty byte string is the token "-". Hex is lowercase.

  p02-int-bits           (widths: comma list of field widths, declaration order)
    decode WIDTHS HEX            -> "ok V1 V2 ... Vn" (unsigned decimal) | "refuse wire"
    encode WIDTHS V1,V2,...,Vn   -> "ok BITS HEX"                        | "refuse range"
      (each V is the request's value text as given; a width is passed as given, 0 and 65
       included; "value_list": true takes the values from input "values", so their count
       can differ from the field count. A driver whose language cannot carry a value
       (above 2^64-1, negative, or not decimal digits; leading zeros are the same
       number) or a count mismatch to the candidate answers "refuse range" itself.
       A decode reply carries no bit count: the driver itself checks the count the
       candidate returned against the sum of the widths and answers
       "refuse wrong_decode_bits" when they differ.)
  p04-floats-compressed
    decode float32|float64 HEX   -> "ok IEEEBITSHEX" (8 or 16 hex digits) | "refuse REASON"
    encode float32|float64 IEEEBITSHEX -> "ok BITS HEX"                  | "refuse REASON"
    decode compressed_probe HEX              -> "ok BITS BOUNDARY OFFSET" | "refuse REASON"
    encode compressed_probe BOUNDARY OFFSET  -> "ok BITS HEX"             | "refuse REASON"
    decode compressed_float MIN MAX RESOLUTION HEX     -> "ok BITS STEP" | "refuse REASON"
    encode compressed_float MIN MAX RESOLUTION STEP    -> "ok BITS HEX"  | "refuse REASON"
      (MIN MAX RESOLUTION are decimal strings as in the request; STEP, BOUNDARY
       and OFFSET are non-negative decimal integers, quantized step indices; an
       encode reply's BITS is passed on as the signed integer the driver reported,
       so a wrong width is a compared value, not a framing fault)
  p06-strings-bytes
    decode string|bytes MAX HEX  -> "ok BITS PAYLOADHEX" | "refuse REASON"
    encode string|bytes MAX HEX  -> "ok BITS WIREHEX"    | "refuse REASON"

Card-scoped transports. Each is selected by a field of the trusted request (or a
runner flag) that only the ledger rows of the card that needs it carry, so a row
without it is translated exactly as before:
  "native_reason": true      p04, p07: the driver's own refusal token is graded
                             unmapped (the wire faults stay apart)
  "surface": "template"      p07: the token line ends in "template" and the
                             template-surface refusal names are graded as given
  "initial_buffer": HEX      p02 native ABI encode: the caller-owned buffer is
                             passed in and the driver returns it after the write
  "lua_load"/"goose_load": "module"   t01 / t04: "@module" leads the token line
  "lobster_native_result": true       t01: decode-result, the full scalar vector
  "rust_decode_bits": true            t01: decode-bits, the consumed bit count last
  "lobster_return_bits": true         t04: the returned bit count is graded
  op "rust-slot-marker"               t01: the registered slot marker
  runner flag --observe-bits          t04: "bits=N" closes a decode reply and an
                                      encode reply's BITS is graded as reported
p08 encode passes the reserved union tag 3 (no arm) to the driver, whose writer
refuses it.

A driver whose candidate raised an error (an exception, a Lua error, a panic the driver
recovered) answers the one word "raise": a completed reply, graded as a wrong answer
({"ok": false, "raised": true} never equals an expected record), so a raised error fails
the case in every referee.

REASON is [a-z0-9_]+. A driver should send the refusal token the conformance
corpus third_party/serialize.py/conformance/*.txt at BASE spells (SPEC.md
§5.1 row 10's recommended read-side `out_of_range` is NOT accepted; its
write-side `invalid_value` is):
past_end, nonzero_padding, trailing_data (wire damage), value_out_of_range or
invalid_value (a value or length off its declared range), non_finite_float,
embedded_nul, invalid_utf8. The bridge names them in the referee's ledger
vocabulary (SPEC_TO_LEDGER); the older ledger names are accepted unchanged.
The bridge carries the driver's own ending to the scorer (tools/compare_cases.py
BRIDGE_EXIT), and names the driver's true exit status on its own last stderr line,
written after the driver has gone:
  0   one completed, well-formed reply (the JSON record is on stdout);
  90  the driver exited 0 with no record at all (missing-output: a hold);
  91  the driver exited 0 with two or more complete records (duplicate-result: a hold);
  92  the driver could not be started: its executable is missing or not executable, or
      its launcher exited 126 or 127 (missing-tool: a hold);
  93  the driver was killed by a signal (a hold; the signal is named);
  94  the driver exited N (nonzero) with no record (missing-output, N kept: a hold);
  95  the driver exited N (nonzero) after a reply (a completed failure: red, "exited N");
  96  the driver exited 0 with one malformed reply (a completed failure: red,
      "invalid response", the driver's status 0 kept);
  97  the bridge itself could not translate the trusted request (an infrastructure hold).
"""
import base64
import json
import re
import subprocess
import sys

DEC = re.compile(r"(0|[1-9][0-9]*)\Z")
HEX = re.compile(r"(-|(?:[0-9a-f]{2})+)\Z")
REASON = re.compile(r"[a-z0-9_]+\Z")

_WIRE = {"past_end": "wire", "nonzero_padding": "wire", "trailing_data": "wire", "wire": "wire"}
_RANGE = ("value_out_of_range", "invalid_value")
P04_NATIVE = ("past_end", "trailing_data", "nonzero_padding", "value_out_of_range", "non_finite_float")
P07_NATIVE = ("past_end", "nonzero_padding", "trailing_data", "value_out_of_range", "invalid_value")
P07_TEMPLATE_READ = ("wrong_cursor_on_spare_count", "reader_live_after_spare_count", "inconsistent_read_error",
                     "reader_field_composition")
P07_TEMPLATE_WRITE = ("writer_modified_on_refusal", "inconsistent_write_error", "unexpected_write_error",
                      "writer_field_composition")
SPEC_TO_LEDGER = {
    "p01-const-enum-flags": {**_WIRE, "rejected": "wire", "invalid_value": "range"},
    "t01-table-scalars": {},
    "t04-table-strings-bytes": {},
    "p05-int128-fixed": {},
    "p08-packet-structs-unions": {},
    "p02-int-bits": {**_WIRE, **{t: "range" for t in _RANGE}, "range": "range"},
    "p04-floats-compressed": {**_WIRE, **{t: "compressed_above_steps" for t in _RANGE},
                              "compressed_above_steps": "compressed_above_steps",
                              "non_finite_float": "non_finite_float"},
    "p06-strings-bytes": {**_WIRE, **{t: "length_out_of_range" for t in _RANGE},
                          "length_out_of_range": "length_out_of_range",
                          "embedded_nul": "interior_null", "interior_null": "interior_null",
                          "invalid_utf8": "invalid_utf8"},
}


def hexarg(s):
    return s if s else "-"


def unhex(tok):
    if not HEX.match(tok):
        raise ValueError("hex")
    return "" if tok == "-" else tok


def bits(tok):
    if not DEC.match(tok):
        raise ValueError("bits")
    return int(tok)


# Field order and JSON scalar types come from the two public pilot schemas.
FLAT_TABLES = {
    "t01-table-scalars": ("t01pilot", "Pilot", (("alpha", "int"), ("beta", "int"),
                                                 ("gamma", "int64"), ("delta", "int"))),
    "t04-table-strings-bytes": ("t04pilot", "Note", (("title", "text"), ("payload", "bytes"), ("seq", "int"))),
}
SIGNED = re.compile(r"0|-?[1-9][0-9]*")
OCTETS = re.compile(r"(?:[0-9a-f]{2})*")


def flat_token(kind, value):
    if kind == "int" and type(value) is int:
        return str(value)
    if kind == "int64" and type(value) is str and SIGNED.fullmatch(value):
        return value
    if kind == "text" and type(value) is str:
        # a lone low surrogate U+DC80..U+DCFF stands for the one byte 0x80..0xFF, so a request
        # can carry text that is not well-formed UTF-8 to the candidate
        return "s:" + value.encode("utf-8", "surrogateescape").hex()
    if kind == "bytes" and type(value) is str:
        raw = base64.b64decode(value, validate=True)
        if base64.b64encode(raw).decode("ascii") == value:
            return "b:" + raw.hex()
    raise ValueError("bad flat table field")


def flat_value(kind, token):
    if kind in ("int", "int64") and SIGNED.fullmatch(token):
        return int(token) if kind == "int" else token
    prefix = {"text": "s:", "bytes": "b:"}.get(kind)
    if prefix and token.startswith(prefix) and OCTETS.fullmatch(token[2:]):
        raw = bytes.fromhex(token[2:])
        return raw.decode("utf-8") if kind == "text" else base64.b64encode(raw).decode("ascii")
    raise ValueError("bad flat table token")


def table_tokens(slot, req):
    unit, root, fields = FLAT_TABLES[slot]
    params = req["params"]
    if slot == "t01-table-scalars" and params.get("rust_decode_bits") is True and req["op"] == "decode":
        original = dict(req, params={k: v for k, v in params.items() if k != "rust_decode_bits"})
        return ["decode-bits", *table_tokens(slot, original)[1:]]
    for flag, flag_slot in (("lua_load", "t01-table-scalars"), ("goose_load", "t04-table-strings-bytes")):
        if slot == flag_slot and params.get(flag) == "module":
            native = dict(req, params={k: v for k, v in params.items() if k != flag})
            return ["@module", *table_tokens(slot, native)]
    native_vector = slot == "t01-table-scalars" and params.get("lobster_native_result") is True
    if native_vector:
        params = {k: v for k, v in params.items() if k != "lobster_native_result"}
    if slot == "t04-table-strings-bytes" and params.get("lobster_return_bits") is True:
        params = {k: v for k, v in params.items() if k != "lobster_return_bits"}
    if params != {"unit": unit, "root": root}:
        raise ValueError("table root")
    op, data = req["op"], req["input"]
    if op == "decode" and set(data) == {"bytes"} and OCTETS.fullmatch(data["bytes"]):
        return ["decode-result" if native_vector else op, root, hexarg(data["bytes"])]
    if op == "encode" and set(data) == {name for name, _ in fields}:
        return [op, root, *(name+"="+flat_token(kind, data[name]) for name, kind in fields)]
    raise ValueError("bad flat table input")


def table_answer(slot, op, rest, observe_bits=False):
    if op == "encode" and len(rest) == 2:
        raw, n = unhex(rest[1]), bits(rest[0])
        if observe_bits or n == len(raw) * 4:
            return {"ok": True, "value": {"bytes": raw, "bits": n}}
    fields = FLAT_TABLES[slot][2]
    if op == "decode" and len(rest) == len(fields) + int(observe_bits):
        value = {}
        if observe_bits:
            key, equals, token = rest[-1].partition("=")
            if key != "bits" or not equals:
                raise ValueError("missing returned bit count")
            value["bits"] = bits(token)
        for (name, kind), field in zip(fields, rest):
            key, equals, token = field.partition("=")
            if key != name or not equals:
                raise ValueError("flat table field order")
            value[name] = flat_value(kind, token)
        return {"ok": True, "value": value}
    raise ValueError("bad flat table reply")


def p05_tokens(req):
    op, p, inp = req["op"], req["params"], req["input"]
    layout = p["layout"]
    keys = {"uint128": (), "int128": ("min", "max"),
            "fixed": ("integer_bits", "fraction_bits", "min", "max"),
            "ufixed": ("integer_bits", "fraction_bits", "min", "max")}[layout]
    operand = hexarg(inp["bytes"]) if op == "decode" else inp["integer"]
    return [op, layout, *(p[key] for key in keys), operand]


def p05_answer(op, rest):
    if len(rest) != 2:
        raise ValueError("p05 response arity")
    if op == "decode":
        if not re.fullmatch(r"0|-?[1-9][0-9]*", rest[1]):
            raise ValueError("p05 decimal integer")
        value = {"bits": bits(rest[0]), "integer": rest[1]}
    else:
        value = {"bits": bits(rest[0]), "bytes": unhex(rest[1])}
    return {"ok": True, "value": value}


def p07_tokens(req):
    op, params, data = req["op"], req["params"], req["input"]
    if params["element"] != {"kind": "uint16"}:
        raise ValueError("p07 requires uint16 elements")
    if "count" in params:
        bounds = ["fixed", params["count"], params["count"]]
    else:
        bounds = ["counted", params["min"], params["max"]]
    if op == "encode":
        payload = ",".join(data["values"])
    elif op == "decode":
        payload = data["bytes"]
    else:
        raise ValueError("p07 operation")
    out = [op, *bounds, payload or "-"]
    if params.get("surface") == "template":
        out.append("template")
    return out


def p07_answer(req, line):
    import re
    parts = line.split(" ")
    decode = req["op"] == "decode"
    if len(parts) == 2 and parts[0] == "refuse":
        if req["params"].get("surface") == "template" and parts[1] in (
                P07_TEMPLATE_READ if decode else P07_TEMPLATE_WRITE):
            return {"ok": False, "reason": parts[1]}
        if req["params"].get("native_reason") is True:
            if parts[1] not in P07_NATIVE:
                raise ValueError("unknown p07 native reason")
            return {"ok": False, "reason": parts[1]}
        reasons = ({"past_end": "wire", "trailing_data": "wire", "nonzero_padding": "wire",
                    "value_out_of_range": "count_out_of_range"} if decode else {"invalid_value": "range"})
        if parts[1] not in reasons:
            raise ValueError("p07 refusal")
        return {"ok": False, "reason": reasons[parts[1]]}
    if len(parts) != 3 or parts[0] != "ok" or re.fullmatch(r"0|[1-9][0-9]*", parts[1]) is None:
        raise ValueError("p07 result")
    bits, payload = int(parts[1]), parts[2]
    if decode:
        values = [] if payload == "-" else payload.split(",")
        if any(re.fullmatch(r"0|[1-9][0-9]*", n) is None or int(n) > 65535 for n in values):
            raise ValueError("p07 uint16")
        value = {"values": values, "bits": bits}
    else:
        if re.fullmatch(r"-|(?:[0-9a-f]{2})+", payload) is None:
            raise ValueError("p07 hex")
        value = {"bytes": "" if payload == "-" else payload, "bits": bits}
    return {"ok": True, "value": value}


def p08_tokens(req):
    op = req["op"]
    layout = req["params"]["layout"]
    item = req["input"]
    if layout not in ("ArmsDisagree", "HoldsUneven"):
        raise ValueError("p08 layout")
    if op == "decode":
        return [op, layout, hexarg(item["bytes"])]
    if op != "encode":
        raise ValueError("p08 operation")
    if layout == "ArmsDisagree":
        if type(item["flag"]) is not bool:
            raise ValueError("p08 flag")
        return [op, layout, item["lead"], str(int(item["flag"])), item["a"], item["b"], item["tail"]]
    union = item["u"]
    tag = union["tag"]
    if tag in ("0", "3"):  # 3 is the reserved tag with no arm: the driver's writer refuses it
        arm = "0"
    elif tag == "1":
        arm = union["narrow"]["n"]
    elif tag == "2":
        arm = union["wide"]["w"]
    else:
        raise ValueError("p08 encode tag")
    return [op, layout, item["lead"], tag, arm, item["tail"]]


def p08_answer(op, rest, req):
    if op == "encode" and len(rest) == 2:
        return {"ok": True, "value": {"bits": bits(rest[0]), "bytes": unhex(rest[1])}}
    if op != "decode" or not all(DEC.fullmatch(v) for v in rest):
        raise ValueError("p08 record")
    if req["params"]["layout"] == "ArmsDisagree" and len(rest) == 6:
        nbits, lead, flag, a, b, tail = rest
        if flag not in ("0", "1"):
            raise ValueError("p08 flag")
        value = {"lead": lead, "flag": flag == "1", "a": a, "b": b, "tail": tail}
    elif req["params"]["layout"] == "HoldsUneven" and len(rest) == 5:
        nbits, lead, tag, arm, tail = rest
        union = {"tag": tag}
        if tag == "1":
            union["narrow"] = {"n": arm}
        elif tag == "2":
            union["wide"] = {"w": arm}
        elif tag != "0" or arm != "0":
            raise ValueError("p08 union")
        value = {"lead": lead, "u": union, "tail": tail}
    else:
        raise ValueError("p08 layout or record width")
    return {"ok": True, "value": dict(value, bits=bits(nbits))}


def tokens(slot, req):
    op, p, inp = req["op"], req["params"], req["input"]
    if slot == "t01-table-scalars" and op == "rust-slot-marker" and p == {} and inp == {}:
        return ["rust-slot-marker"]
    if op not in ("decode", "encode"):
        raise ValueError("op")
    if slot == "p02-int-bits" and "go_surface" in p:
        fields = p["schema"]["fields"]
        widths = ",".join(str(f["width"]) for f in fields)
        values = hexarg(inp["bytes"]) if op == "decode" else ",".join(str(inp[f["name"]]) for f in fields)
        return [op, widths, values, p["go_surface"], ",".join(f["kind"] for f in fields)]
    if slot in FLAT_TABLES:
        return table_tokens(slot, req)
    if slot == "p05-int128-fixed":
        return p05_tokens(req)
    if slot == "p07-packet-arrays":
        return p07_tokens(req)
    if slot == "p08-packet-structs-unions":
        return p08_tokens(req)
    if slot == "p01-const-enum-flags":
        if p != {"layout": "Sample"}:
            raise ValueError("p01 layout")
        if op == "decode":
            return [op, "Sample", hexarg(inp["bytes"])]
        if op == "encode":
            return [op, "Sample", inp["state"], inp["mask"]]
        raise ValueError("p01 operation")
    if slot == "p02-int-bits":
        fields = p["schema"]["fields"]
        widths = ",".join(str(int(f["width"])) for f in fields)
        if p.get("native_abi") is True:
            if op == "decode":
                return ["decode-abi", widths or "-", hexarg(inp["bytes"])]
            values = ",".join(str(inp[f["name"]]) for f in fields)
            argv = ["encode-abi", widths or "-", values or "-", str(p["capacity"])]
            if "initial_buffer" in p:
                argv.append(hexarg(p["initial_buffer"]))
            return argv
        if op == "decode":
            return [op, widths, hexarg(inp["bytes"])]
        if p.get("value_list") is True:
            return [op, widths, ",".join(str(v) for v in inp["values"])]
        return [op, widths, ",".join(str(inp[f["name"]]) for f in fields)]
    if slot == "p04-floats-compressed":
        lay = p["layout"]
        if lay in ("float32", "float64"):
            return [op, lay, hexarg(inp["bytes"]) if op == "decode" else inp["bits"]]
        if lay == "compressed_value":
            return [op, lay, p["min"], p["max"], p["resolution"],
                    inp["integer"] if op == "decode" else inp["bits"]]
        if lay == "compressed_probe":
            return [op, lay, hexarg(inp["bytes"])] if op == "decode" else [op, lay, inp["boundary"], inp["offset"]]
        if lay == "compressed_float":
            return [op, lay, p["min"], p["max"], p["resolution"],
                    hexarg(inp["bytes"]) if op == "decode" else inp["integer"]]
        raise ValueError("layout")
    if slot == "p06-strings-bytes":
        return [op, p["layout"], p["max"], hexarg(inp["bytes"])]
    raise ValueError("slot")


def answer(slot, req, line, observe_bits=False):
    if slot == "t01-table-scalars" and req["op"] == "rust-slot-marker":
        tag, sep, raw = line.partition(" ")
        if tag != "ok" or not sep or raw != "-" and (not raw or not OCTETS.fullmatch(raw)):
            raise ValueError("invalid Rust slot marker reply")
        return {"ok": True, "value": {"slot": "" if raw == "-" else bytes.fromhex(raw).decode("utf-8")}}
    if slot == "p07-packet-arrays":
        return p07_answer(req, line)
    if line == "raise":
        # the candidate raised an error: a completed failure, never equal to an expected record
        return {"ok": False, "raised": True}
    parts = line.split(" ")
    if slot == "p02-int-bits" and req["params"].get("native_abi") is True:
        if len(parts) < 2 or parts[0] != "ok":
            raise ValueError("native status")
        status = int(parts[1])
        value = {"status": status}
        if status != 0:
            if len(parts) != 2:
                raise ValueError("refusal payload")
        elif req["op"] == "encode":
            inspect_buffer = "initial_buffer" in req["params"]
            if len(parts) != (6 if inspect_buffer else 5):
                raise ValueError("native encode result")
            value.update(bits=int(parts[2]), nout=int(parts[3]), bytes=unhex(parts[4]))
            if inspect_buffer:
                value["buffer"] = unhex(parts[5])
        else:
            fields = req["params"]["schema"]["fields"]
            if len(parts) != 3 + len(fields) or not all(DEC.fullmatch(x) for x in parts[3:]):
                raise ValueError("native decode result")
            value.update(bits=int(parts[2]), values=parts[3:])
        return {"ok": True, "value": value}
    if slot == "p02-int-bits" and "go_surface" in req["params"]:
        if len(parts) == 2 and parts[0] == "refuse" and REASON.fullmatch(parts[1]):
            return {"ok": False, "reason": parts[1]}
        if req["op"] == "decode":
            fields = req["params"]["schema"]["fields"]
            if parts[0] != "ok" or len(parts) != 2 + len(fields):
                raise ValueError("Go decode result")
            return {"ok": True, "value": {"bits": bits(parts[1]), "fields": dict(zip(
                (f["name"] for f in fields), parts[2:]))}}
    if len(parts) == 2 and parts[0] == "refuse" and REASON.match(parts[1]):
        if slot == "p04-floats-compressed" and req["params"].get("native_reason") is True:
            # a row that names the native refusal: the three wire faults stay apart
            if parts[1] not in P04_NATIVE:
                raise ValueError("unknown p04 native reason")
            return {"ok": False, "reason": parts[1]}
        return {"ok": False, "reason": SPEC_TO_LEDGER[slot].get(parts[1], parts[1])}
    if not parts or parts[0] != "ok":
        raise ValueError("verdict")
    op, p = req["op"], req["params"]
    rest = parts[1:]
    if slot == "t01-table-scalars" and p.get("lobster_native_result") is True:
        if op == "decode" and rest and all(SIGNED.fullmatch(token) for token in rest):
            # the full vector, including an empty, short or surplus result
            return {"ok": True, "value": {"bits": int(rest[0]), "values": rest[1:]}}
        if op == "encode" and len(rest) == 2 and SIGNED.fullmatch(rest[0]):
            return {"ok": True, "value": {"bits": int(rest[0]), "bytes": unhex(rest[1])}}
        raise ValueError("malformed Lobster scalar result")
    if slot == "t04-table-strings-bytes" and p.get("lobster_return_bits") is True:
        if op == "encode" and len(rest) == 2 and SIGNED.fullmatch(rest[0]):
            return {"ok": True, "value": {"bytes": unhex(rest[1]), "bits": int(rest[0])}}
        if op == "decode" and len(rest) == 4 and SIGNED.fullmatch(rest[-1]):
            record = table_answer(slot, op, rest[:-1])
            record["value"]["bits"] = int(rest[-1])
            return record
        raise ValueError("Lobster T04 reply")
    if slot in FLAT_TABLES:
        if slot == "t01-table-scalars" and op == "decode" and p.get("rust_decode_bits") is True:
            reply = table_answer(slot, op, rest[:-1])
            reply["value"]["bits"] = bits(rest[-1])
            return reply
        return table_answer(slot, op, rest, observe_bits)
    if slot == "p05-int128-fixed":
        return p05_answer(op, rest)
    if slot == "p08-packet-structs-unions":
        return p08_answer(op, rest, req)
    if slot == "p01-const-enum-flags" and op == "decode":
        if len(rest) != 3 or not all(DEC.fullmatch(word) for word in rest):
            raise ValueError("p01 state and mask")
        return {"ok": True, "value": {"bits": bits(rest[0]), "state": rest[1], "mask": rest[2]}}
    if slot == "p02-int-bits" and op == "decode":
        fields = p["schema"]["fields"]
        if len(rest) != len(fields) or not all(DEC.match(v) for v in rest):
            raise ValueError("values")
        return {"ok": True, "value": {f["name"]: v for f, v in zip(fields, rest)}}
    if slot == "p04-floats-compressed" and p["layout"] == "compressed_value":
        if len(rest) != 1:
            raise ValueError("compressed arithmetic reply")
        if op == "decode" and re.fullmatch("[0-9a-f]{8}", rest[0]):
            return {"ok": True, "value": {"bits": rest[0]}}
        if op == "encode" and DEC.fullmatch(rest[0]):
            return {"ok": True, "value": {"integer": rest[0]}}
        raise ValueError("compressed arithmetic value")
    if slot == "p04-floats-compressed" and op == "decode":
        if p["layout"] in ("float32", "float64"):
            width = 8 if p["layout"] == "float32" else 16
            if len(rest) != 1 or not re.fullmatch("[0-9a-f]{%d}" % width, rest[0]):
                raise ValueError("ieee bits")
            return {"ok": True, "value": {"bits": rest[0]}}
        if p["layout"] == "compressed_probe":
            if len(rest) != 3 or not all(DEC.fullmatch(v) for v in rest[1:]):
                raise ValueError("probe steps")
            return {"ok": True, "value": {"boundary": rest[1], "offset": rest[2], "bits": bits(rest[0])}}
        if len(rest) != 2 or not DEC.match(rest[1]):
            raise ValueError("step")
        return {"ok": True, "value": {"integer": rest[1], "bits": bits(rest[0])}}
    if len(rest) != 2:
        raise ValueError("bits hex")
    if slot == "p04-floats-compressed" and op == "encode":
        # the integer the driver reported: the width is part of the graded value
        if not SIGNED.fullmatch(rest[0]):
            raise ValueError("float encode bit count")
        return {"ok": True, "value": {"bytes": unhex(rest[1]), "bits": int(rest[0])}}
    value = {"bytes": unhex(rest[1]), "bits": bits(rest[0])}
    if slot == "p06-strings-bytes" and op == "decode" and p["layout"] == "string":
        value["text"] = bytes.fromhex(value["bytes"]).decode("utf-8")
    return {"ok": True, "value": value}


def ending(status, line):
    """End the bridge with its status, its own line last on stderr after the driver has gone."""
    sys.stdout.flush()
    sys.stderr.flush()
    sys.stderr.write(f"\nline_bridge: {line}\n")
    sys.stderr.flush()
    return status


def main(argv):
    if len(argv) < 3:
        return 2
    slot, runner = argv[1], argv[2:]
    observe_bits = runner[0] == "--observe-bits"
    if observe_bits:
        if slot != "t04-table-strings-bytes" or len(runner) < 2:
            return 2
        runner = runner[1:]
    try:
        req = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        toks = tokens(slot, req)
    except Exception as exc:  # the trusted request, not the submission: never a red
        return ending(97, f"bridge error: cannot translate the request ({type(exc).__name__})")
    try:
        proc = subprocess.run(runner + toks, input=(" ".join(toks) + "\n").encode("ascii"),
                              stdout=subprocess.PIPE)
    except OSError as exc:  # no such executable, or not executable: nothing was run
        return ending(92, f"driver could not be started ({type(exc).__name__})")
    # The driver's own ending, kept apart from a wrong answer (tools/compare_cases.py
    # BRIDGE_EXIT); its true status is named on the bridge's last stderr line.
    code = proc.returncode
    if code in (126, 127):
        return ending(92, f"driver could not be started (exit {code})")
    if code < 0 or 128 < code <= 192:
        return ending(93, f"driver ended on signal {-code if code < 0 else code - 128}")
    if code != 0:
        if not proc.stdout.strip():
            # its own nonzero exit and no record at all: missing output, the status kept
            return ending(94, f"driver exited {code} with no record")
        # its own nonzero exit beside a reply: a completed failure, the status kept
        return ending(95, f"driver exited {code} after a reply")
    # A driver that exited 0 without one completed record gave no answer to compare:
    # 90 for no record at all, 91 for two or more complete ones. The scorer holds
    # both (tools/compare_cases.py BRIDGE_EXIT); neither is a wrong answer.
    lines = [line for line in proc.stdout.split(b"\n") if line.strip()]
    if not lines:
        return ending(90, "driver exited 0 with no record")
    if len(lines) > 1 and all(re.match(rb"(ok|refuse)( |\r?$)", line) for line in lines):
        return ending(91, "driver exited 0 with more than one record")
    try:
        out = proc.stdout.decode("ascii")
        if not out.endswith("\n") or out.count("\n") != 1:
            raise ValueError("framing")
        record = answer(slot, req, out[:-1].rstrip("\r"), observe_bits)
    except Exception:  # anything the reply makes the reader trip on is a malformed reply
        return ending(96, "driver exited 0 with a malformed reply")
    sys.stdout.write(json.dumps(record, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
