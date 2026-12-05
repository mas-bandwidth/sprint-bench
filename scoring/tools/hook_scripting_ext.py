"""Native registration and assembled-runtime observations for the three scripting ABIs."""

import json

LANGUAGES = frozenset({"goose2", "js2", "lobster2"})

JS_EXPORTS = {
    "p01": ["p01Run"], "p02": ["p02Encode", "p02Decode"], "p03": ["encode", "decode"],
    "p04": ["p04EncodeFloat32", "p04DecodeFloat32", "p04EncodeFloat64", "p04DecodeFloat64",
            "p04EncodeCompressed", "p04DecodeCompressed", "p04EncodeCompressedProbe", "p04DecodeCompressedProbe"],
    "p05": ["p05Run"], "p06": ["p06Encode", "p06Decode"], "p07": ["p07Run"],
    "p08": ["p08Run"], "t01": ["t01Run"], "t04": ["t04Run"],
}

JS_EXPORT_CHECK = """
import * as runtime from "./assembled-runtime.mjs";
const names = process.argv.slice(2);
const missing = names.filter(name => typeof runtime[name] !== "function");
process.stdout.write(JSON.stringify({ok: true, value: {missing}}) + "\\n");
"""

# Preserve the entire native return tuple, including a refusal, as an observation.
# The parent compares it. This probe receives only the requested inputs.
JS_COMPRESSED_READ = r"""
import { readFileSync } from "node:fs";
import { p04DecodeCompressed } from "./assembled-runtime.mjs";
const {params, input} = JSON.parse(readFileSync(0, "utf8"));
const reply = p04DecodeCompressed(Number(params.min), Number(params.max),
                                  Number(params.resolution), Uint8Array.from(Buffer.from(input.bytes, "hex")));
process.stdout.write(JSON.stringify({ok: true, value: {reply}}) + "\n");
"""

# Both helpers are also public functions in the assembled Goose module.
GOOSE_STEP_CHECK = r'''
import goose2;
fn main() {
    let steps = goose2::p04_compressed_steps(0.0, 3.0, 1.0);
    let bits = goose2::p04_compressed_bits(0.0, 3.0, 1.0);
    print("{\"ok\":true,\"value\":{\"steps\":", steps, ",\"bits\":", bits, "}}");
}
'''


def access_source(lang, slot):
    """Inspect the real registry. Lobster permits an unimplemented error from the hook."""
    if lang == "goose2":
        body = '_, present := slots[name]\n    return map[string]bool{"registered": present}'
    elif lang == "js2":
        body = """count := 0
    for _, marker := range slots {
        if string(marker) == name { count++ }
    }
    return map[string]bool{"registered": count == 1}"""
    elif lang == "lobster2":
        body = """hook := slotHooks[name]
    observed := map[string]bool{"registered": hook != nil, "callable": false}
    if hook != nil {
        func() {
            defer func() { _ = recover() }()
            _ = hook()
            observed["callable"] = true
        }()
    }
    return observed"""
    else:
        raise ValueError(f"unsupported scripting registry {lang}")
    return f"package {lang}\n\nfunc SprintBenchHookObservation() map[string]bool {{\n    name := {json.dumps(slot)}\n    {body}\n}}\n"


def runtime_source_body(lang):
    if lang == "goose2":
        return "return Runtime()"
    if lang == "js2":
        return "return string(RuntimeSource())"
    return None


def _pairs(tag, lang):
    """Small values derived from the public schemas; ordinary ledger coverage is separate."""
    def packet(params, fields, raw, bits, decoded=None):
        wire = {"bytes": raw.hex()}
        return [
            ("encode", params, fields, dict(wire, bits=bits)),
            ("decode", params, wire, dict(fields, bits=bits) if decoded is None else decoded),
        ]

    if tag == "p01":
        return packet({"layout": "Sample"}, {"state": "0", "mask": "0"}, bytes([5, 0]), 13)
    if tag == "p02":
        fields = [{"name": "n", "kind": "bits", "width": "9"}]
        values = {"n": "257"}
        return packet({"schema": {"type": "Sample", "fields": fields}}, values, (257).to_bytes(2, "little"), 9, values)
    if tag == "p03":
        return packet({"min": "-2", "max": "5"}, {"integer": "3"}, bytes([3 - (-2)]), 3)
    if tag == "p04":
        pairs = []
        for size in (4, 8):
            bits = "0" * (size * 2)
            pairs.extend(packet({"layout": f"float{8 * size}"}, {"bits": bits}, bytes(size), 8 * size, {"bits": bits}))
        limits = {"min": "0", "max": "3", "resolution": "1"}
        pairs.extend(packet(dict(limits, layout="compressed_float"), {"integer": "2"}, bytes([2]), 2))
        if lang == "js2":
            # The second step starts at bit 10. Use a different pair from the card's golden.
            boundary, offset = 789, 4873
            wire = (boundary | (offset << 10)).to_bytes(3, "little")
            pairs.extend(packet({"layout": "compressed_probe"},
                                {"boundary": str(boundary), "offset": str(offset)}, wire, 24))
            # Binary32 rounding gives three steps (two wire bits). A binary64 quotient
            # of the rounded operands followed immediately by ceil gives four.
            fold = {"layout": "compressed_float", "min": "0", "max": "0.3", "resolution": "0.1"}
            pairs.extend(packet(fold, {"integer": "3"}, bytes([3]), 2))
        if lang == "goose2":
            params = dict(limits, layout="compressed_value")
            pairs += [("encode", params, {"bits": "40000000"}, {"integer": "2"}),
                      ("decode", params, {"integer": "2"}, {"bits": "40000000"})]
        return pairs
    if tag == "p05":
        pairs = packet({"layout": "uint128"}, {"integer": "9"}, (9).to_bytes(16, "little"), 128)
        for layout in ("int128", "fixed", "ufixed"):
            params = {"layout": layout, "min": "0", "max": "3"}
            if layout != "int128":
                params.update(integer_bits="8", fraction_bits="1")
            value = 2
            bits = 2 if layout == "int128" else 3
            pairs.extend(packet(params, {"integer": str(value)}, bytes([value]), bits))
        return pairs
    if tag == "p06":
        pairs = []
        for layout in ("string", "bytes"):
            decoded = {"bytes": "61", "bits": 16}
            if layout == "string":
                decoded["text"] = "a"
            pairs.extend(packet({"layout": layout, "max": "8"}, {"bytes": "61"}, b"\x01a", 16, decoded))
        return pairs
    if tag == "p07":
        return packet({"element": {"kind": "uint16"}, "count": "1"}, {"values": ["4660"]}, (4660).to_bytes(2, "little"), 16)
    if tag == "p08":
        zero = "0"
        arms = {"lead": zero, "flag": False, "a": zero, "b": zero, "tail": zero}
        holds = {"lead": zero, "u": {"tag": zero}, "tail": zero}
        return (packet({"layout": "ArmsDisagree"}, arms, bytes(2), 16)
                + packet({"layout": "HoldsUneven"}, holds, bytes(3), 18))
    if tag in ("t01", "t04"):
        if tag == "t01":
            params = {"unit": "t01pilot", "root": "Pilot"}
            defaults = {"alpha": -7, "beta": 12345, "gamma": "0", "delta": 400}
        else:
            params = {"unit": "t04pilot", "root": "Note"}
            defaults = {"title": "", "payload": "", "seq": 7}
        return packet(params, defaults, bytes([1]) + bytes(9), 80, defaults)
    raise ValueError(f"unsupported assembled-runtime slot {tag}")


# Switch only the imported module of the trusted driver, using normal language
# namespaces. Candidate code and the original (standalone) driver stay untouched.
GOOSE_PREPARE = r"""
import pathlib
import re
import sys

tag = sys.argv[1]
source = pathlib.Path("driver.goose").read_text()
old = f"import .{tag};"
if source.count(old) != 1:
    raise ValueError("unexpected standalone Goose driver import")
source = source.replace(old, "import goose2;")
names = r"(?:encode|decode)" if tag == "p03" else tag + r"_\w+"
source = re.sub(r"\b(" + names + r")(?=\()", r"goose2::\1", source)
pathlib.Path("driver_assembled.goose").write_text(source)
"""

# The candidate receives the native request only. The trusted parent compares
# the returned typed result for the named case. Forward the native driver and
# line bridge exit/signal unchanged.
RUN = """
import json
import os
from pathlib import Path
import subprocess
import sys

lang, tag = sys.argv[1:]
request = json.loads(Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes())
params = dict(request["params"])
operation = params.pop("operation")
request.update(op=operation, params=params)
os.chdir(".trial-other")
if lang == "js2":
    driver = ["node", "driver.mjs", str(Path("assembled-runtime.mjs").resolve())]
    if operation == "observe-compressed-decode":
        driver = ["node", "scripting-compressed.mjs"]
    if operation == "inspect-exports":
        driver = ["node", "scripting-exports.mjs", *request["input"]["names"]]
else:
    import shutil
    executable = shutil.which("goose")
    if executable is None:
        sys.exit(92)
    os.environ["GOOSE_STDLIB"] = str(Path(executable).resolve().parent / "stdlib")
    driver = [executable, "run", "driver_assembled.goose"]
    if operation == "observe-steps":
        driver = [executable, "run", "scripting-steps.goose"]
if operation not in ("inspect-exports", "observe-steps", "observe-compressed-decode") and tag != "p03":
    if lang == "goose2":
        driver.append("--")
    driver = [sys.executable, "-I", "line_bridge.py", request["slot"], *driver]
try:
    result = subprocess.run(driver, input=json.dumps(request).encode() + b"\\n")
except (FileNotFoundError, PermissionError):
    sys.exit(92)
if result.returncode < 0:
    os.kill(os.getpid(), -result.returncode)
sys.exit(result.returncode)
"""


def native_recipe(lang, slot):
    if lang == "lobster2":
        return [], "", [], []
    if lang not in {"js2", "goose2"}:
        raise ValueError(f"unsupported assembled runtime {lang}")
    tag = slot.split("-", 1)[0]
    rows = []
    for op, params, inputs, value in _pairs(tag, lang):
        request = {"v": 1, "slot": slot, "op": "assembled-runtime",
                   "params": dict(params, operation=op), "input": inputs}
        rows.append({"request": request, "expected": {"ok": True, "value": value}})
    assets = []
    build = ""
    if lang == "goose2":
        assets.append(("prepare_assembled.py", GOOSE_PREPARE))
        build = '\n/bin/cp assembled-runtime.goose goose2.goose\n/usr/bin/python3 -I prepare_assembled.py "$tag"\n'
        if tag == "p04":
            assets.append(("scripting-steps.goose", GOOSE_STEP_CHECK))
            rows.append({"request": {"v": 1, "slot": slot, "op": "assembled-runtime",
                                     "params": {"operation": "observe-steps"}, "input": {}},
                         "expected": {"ok": True, "value": {"steps": 3, "bits": 2}}})
    else:
        if tag == "p04":
            # The two neighboring indices from the public conformance record
            # distinguish the rounded product plus rounded sum from a fused calculation.
            assets.append(("scripting-compressed.mjs", JS_COMPRESSED_READ))
            limits = {"layout": "compressed_float", "operation": "observe-compressed-decode",
                      "min": "30423614405477505635920876929024",
                      "max": "340282346638528859811704183484516925440",
                      "resolution": "20282409603651670423947251286016"}
            for wire, reply in (
                ("fdffff", ["ok", 16777213, 24]),
                ("feffff", ["non_finite_float"]),
            ):
                rows.append({"request": {"v": 1, "slot": slot, "op": "assembled-runtime",
                                         "params": limits, "input": {"bytes": wire}},
                             "expected": {"ok": True, "value": {"reply": reply}}})
        assets.append(("scripting-exports.mjs", JS_EXPORT_CHECK))
        rows.append({"request": {"v": 1, "slot": slot, "op": "assembled-runtime",
                                 "params": {"operation": "inspect-exports"}, "input": {"names": JS_EXPORTS[tag]}},
                     "expected": {"ok": True, "value": {"missing": []}}})
    return rows, build, assets, ["/usr/bin/python3", "-I", "-c", RUN, lang, tag]
