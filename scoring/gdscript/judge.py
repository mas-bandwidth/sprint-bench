"""GDScript referee for the p03 bridge. Candidate code runs as the local user (no sandbox)."""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import compare_cases as judge


def ident_for(low, high):
    return "R_" + str(low).replace("-", "m") + "_" + str(high).replace("-", "m")


def build_unit_and_main(ledger, build_dir, artifacts_dir):
    pairs = set()
    for request_bytes, _expected in ledger:
        req = judge.parse(request_bytes)
        bounds = req["params"]
        if set(bounds) != {"min", "max"}:
            raise ValueError("expected integer bounds")
        for v in bounds.values():
            if not isinstance(v, str) or not re.fullmatch(r"(0|-?[1-9][0-9]*)", v):
                raise ValueError("invalid integer")
        low, high = int(bounds["min"]), int(bounds["max"])
        if not -(1 << 63) <= low <= high < (1 << 63):
            raise ValueError("unsupported bounds")
        pairs.add((low, high))

    decls = []
    decode_cases = []
    encode_cases = []
    for low, high in sorted(pairs):
        ident = ident_for(low, high)
        default = min(max(0, low), high)
        decls.append(f"type {ident} {{\n value int64 = {default} | min = {low}, max = {high}\n}}")
        key = f"{low}:{high}"
        decode_cases.append(
            f'\t\t\t"{key}":\n'
            f'\t\t\t\tvar v = Trial.New{ident}()\n'
            f'\t\t\t\tif not Trial._read_{ident}(r, v):\n'
            f'\t\t\t\t\t_refuse("wire")\n'
            f'\t\t\t\t\treturn\n'
            f'\t\t\t\tvar bits := r.bit_index\n'
            f'\t\t\t\tif not r.read_end():\n'
            f'\t\t\t\t\t_refuse("wire")\n'
            f'\t\t\t\t\treturn\n'
            f'\t\t\t\tprint(JSON.stringify({{"ok": true, "value": {{"integer": str(v.value), "bits": bits}}}}))\n'
        )
        encode_cases.append(
            f'\t\t\t"{key}":\n'
            f'\t\t\t\tvar v = Trial.New{ident}()\n'
            f'\t\t\t\tv.value = int(parsed[1])\n'
            f'\t\t\t\tif not Trial.Write{ident}(w, v):\n'
            f'\t\t\t\t\t_refuse("range")\n'
            f'\t\t\t\t\treturn\n'
            f'\t\t\t\tvar bits := w.bit_index\n'
            f'\t\t\t\tvar out := w.finish()\n'
            f'\t\t\t\tprint(JSON.stringify({{"ok": true, "value": {{"bytes": out.hex_encode(), "bits": bits}}}}))\n'
        )

    unit_dir = build_dir / "unit"
    unit_dir.mkdir(parents=True, exist_ok=True)
    (unit_dir / "Trial.schema").write_text("package trial\n\n" + "\n".join(decls) + "\n")

    main_gd = (
        'extends SceneTree\n\n'
        'const Trial = preload("res://Trial.gd")\n'
        'const BitReader = preload("res://schema_bit_reader.gd")\n'
        'const BitWriter = preload("res://schema_bit_writer.gd")\n\n'
        'func _init() -> void:\n'
        '\t_run()\n'
        '\tquit(0)\n\n'
        'func _refuse(why: String) -> void:\n'
        '\tprint(JSON.stringify({"ok": false, "reason": why}))\n\n'
        'func _parse_i64(s: String) -> Array:\n'
        '\tif s.is_empty():\n'
        '\t\treturn [false, 0]\n'
        '\tvar neg := false\n'
        '\tvar idx := 0\n'
        '\tif s[0] == "-":\n'
        '\t\tneg = true\n'
        '\t\tidx = 1\n'
        '\t\tif s.length() == 1:\n'
        '\t\t\treturn [false, 0]\n'
        '\tif s.length() - idx > 1 and s[idx] == "0":\n'
        '\t\treturn [false, 0]\n'
        '\tvar acc: int = 0\n'
        '\tfor i in range(idx, s.length()):\n'
        '\t\tvar c := s.unicode_at(i) - 48\n'
        '\t\tif c < 0 or c > 9:\n'
        '\t\t\treturn [false, 0]\n'
        '\t\tif not neg:\n'
        '\t\t\tif acc > 922337203685477580 or (acc == 922337203685477580 and c > 7):\n'
        '\t\t\t\treturn [false, 0]\n'
        '\t\t\tacc = acc * 10 + c\n'
        '\t\telse:\n'
        '\t\t\tif acc < -922337203685477580 or (acc == -922337203685477580 and c > 8):\n'
        '\t\t\t\treturn [false, 0]\n'
        '\t\t\tacc = acc * 10 - c\n'
        '\tif neg and acc == 0:\n'
        '\t\treturn [false, 0]\n'
        '\treturn [true, acc]\n\n'
        'func _hex_to_bytes(h: String) -> Array:\n'
        '\tif (h.length() & 1) != 0:\n'
        '\t\treturn [false, PackedByteArray()]\n'
        '\tvar out := PackedByteArray()\n'
        '\tout.resize(h.length() >> 1)\n'
        '\tfor i in range(0, h.length(), 2):\n'
        '\t\tvar sub := h.substr(i, 2)\n'
        '\t\tif not sub.is_valid_hex_number(false):\n'
        '\t\t\treturn [false, PackedByteArray()]\n'
        '\t\tout[i >> 1] = sub.hex_to_int()\n'
        '\treturn [true, out]\n\n'
        'func _run() -> void:\n'
        '\tvar text := FileAccess.get_file_as_string("res://inputs/request.json")\n'
        '\tvar req = JSON.parse_string(text)\n'
        '\tif typeof(req) != TYPE_DICTIONARY:\n'
        '\t\tquit(2)\n'
        '\t\treturn\n'
        '\tvar params: Dictionary = req["params"]\n'
        '\tvar key := str(params["min"]) + ":" + str(params["max"])\n'
        '\tvar op := str(req["op"])\n'
        '\tvar inp: Dictionary = req["input"]\n'
        '\tif op == "decode":\n'
        '\t\tvar hb := _hex_to_bytes(str(inp["bytes"]))\n'
        '\t\tif not hb[0]:\n'
        '\t\t\t_refuse("wire")\n'
        '\t\t\treturn\n'
        '\t\tvar r := BitReader.new(hb[1])\n'
        '\t\tmatch key:\n'
        + "".join(decode_cases)
        + '\t\t\t_:\n'
        '\t\t\t\tquit(2)\n'
        '\telif op == "encode":\n'
        '\t\tvar parsed := _parse_i64(str(inp["integer"]))\n'
        '\t\tif not parsed[0]:\n'
        '\t\t\t_refuse("range")\n'
        '\t\t\treturn\n'
        '\t\tvar w := BitWriter.new()\n'
        '\t\tmatch key:\n'
        + "".join(encode_cases)
        + '\t\t\t_:\n'
        '\t\t\t\tquit(2)\n'
        '\telse:\n'
        '\t\tquit(2)\n'
    )
    return main_gd


