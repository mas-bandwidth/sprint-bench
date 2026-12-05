"""Scorer-owned registration and native-runtime observations on the scripting legs.

A registered BASE stub is the correct Go control on these cards. The behavior
belongs to the native slot. Lua and Moo generate their foundation from the
submitted repository's own embedded assets; no scorer copy of it is used.
"""
from __future__ import annotations

import json
from pathlib import Path

import hook_go_jvm_cs

SLOTS = hook_go_jvm_cs.SLOTS
EXTENSIONS = {"lua2": "lua", "moo2": "moo", "js2": "mjs", "goose2": "goose", "lobster2": "lobster"}
# These small, public inputs use the token interface in each published brief.
# Keep the expected reply in the parent only.
TOKEN_EXAMPLES = {
    "p01": (["encode", "Sample", "2", "25"], "ok 13 4519"),
    "p05": (["encode", "uint128", "1"], "ok 128 01000000000000000000000000000000"),
    "p07": (["encode", "fixed", "1", "1", "258"], "ok 16 0201"),
    "p08": (["encode", "HoldsUneven", "23", "2", "120347809123", "815"], "ok 55 d7b1eaa402fe32"),
    "t01": (["encode", "Pilot", "alpha=-7", "beta=12345", "gamma=0", "delta=400"], "ok 80 01000000000000000000"),
    "t04": (["encode", "Note", "title=s:", "payload=b:", "seq=7"], "ok 80 01000000000000000000"),
}


def applies(lang, slot):
    return lang in EXTENSIONS and slot in SLOTS


def _row(slot, op, inputs, value):
    return {"request": {"v": 1, "slot": slot, "op": op, "params": {}, "input": inputs},
            "expected": {"ok": True, "value": value}}


def _local_native_row(lang, slot):
    tag = slot.split("-", 1)[0]
    if tag in TOKEN_EXAMPLES:
        words, reply = TOKEN_EXAMPLES[tag]
        return _row(slot, "assembled-runtime", {"tokens": words}, {"reply": reply})
    if lang == "lua2" and tag == "p03":
        return _row(slot, "assembled-runtime", {"tokens": ["-5", "10", "4", "07"]},
                    {"reply": "09 4 2 4"})
    # These cards give no compulsory module export name. They require the
    # standalone codec and that loading the whole generated runtime succeeds.
    return _row(slot, "assembled-runtime", {"tokens": []}, {"reply": "loaded"})


def hook_rows(lang, slot):
    if not applies(lang, slot):
        raise ValueError(f"unsupported scripting slot: {lang}/{slot}")
    observed = {"registered": True}
    if lang == "lobster2":
        observed["callable"] = True
    registration = _row(slot, "registered-slot", {}, observed)
    if lang in ("lua2", "moo2"):
        rows = [registration, _local_native_row(lang, slot)]
        if lang == "moo2" and slot == "p04-floats-compressed":
            # Both examples are specified by this card, including the float32 rounding edge.
            rows.append(_row(slot, "assembled-runtime", {"tokens": ["0", "10", "0.01", "-1", "0.7", "0.01"]},
                             {"pairs": [1000, 10, 171, 8]}))
        return rows
    import hook_scripting_ext as ext
    return [registration, *ext.native_recipe(lang, slot)[0]]


def _access(lang, slot):
    if lang == "lua2":
        lookup = f'entry, present := slotsByName["{slot}"]\n\treturn map[string]bool{{"registered": present && entry.name == "{slot}"}}'
        runtime = "return buildRuntime()"
    elif lang == "moo2":
        lookup = f'return map[string]bool{{"registered": slots["{slot}"] != nil}}'
        runtime = "return runtimeSource"
    else:
        import hook_scripting_ext as ext
        return ext.access_source(lang, slot), ext.runtime_source_body(lang)
    return f"package {lang}\n\nfunc SprintBenchHookObservation() map[string]bool {{\n\t{lookup}\n}}\n", runtime


def _main(lang):
    return f'''package main

import (
    "encoding/json"
    "io"
    "os"
    probed "github.com/mas-bandwidth/schema/v3/internal/codegen/{lang}"
)

func main() {{
    if len(os.Args) == 2 && os.Args[1] == "--runtime" {{
        if _, err := io.WriteString(os.Stdout, probed.SprintBenchRuntime()); err != nil {{ os.Exit(1) }}
        return
    }}
    if err := json.NewEncoder(os.Stdout).Encode(map[string]any{{"ok":true, "value":probed.SprintBenchHookObservation()}}); err != nil {{ os.Exit(1) }}
}}
'''


# The native observer prints one JSON value for the protected parent. The
# candidate's own stdout, exit status and signals flow directly to the wall.
REPORT = r'''
local function scripting_report(...)
    if select("#", ...) ~= 1 or type((...)) ~= "string" then
        print('{"ok":true,"value":{"invalid_return":true}}')
        return
    end
    local value = ...
    local out = {}
    for i = 1, #value do
        local byte = string.byte(value, i)
        if byte < 32 or byte > 126 then
            print('{"ok":true,"value":{"invalid_return":true}}')
            return
        end
        if byte == 34 or byte == 92 then out[#out + 1] = "\\" end
        out[#out + 1] = string.char(byte)
    end
    print('{"ok":true,"value":{"reply":"' .. table.concat(out) .. '"}}')
end
'''

LUA_TOKEN = '''
if type(runtime) ~= "table" or type(runtime[entry]) ~= "function" then
    print('{"ok":true,"value":{"missing_export":true}}')
else
    scripting_report(runtime[entry](arg))
end
'''
LUA_RANGED = '''
if type(runtime) ~= "table" or type(runtime.putRanged) ~= "function" or type(runtime.getRanged) ~= "function" then
    print('{"ok":true,"value":{"missing_export":true}}')
else
    local lo, hi, v = tonumber(arg[1]), tonumber(arg[2]), tonumber(arg[3])
    local w = runtime.BitWriter.new()
    runtime.putRanged(w, lo, hi, v)
    local bits = w.bits_written
    w:flush()
    local bytes = w:bytes()
    local raw = string.char(tonumber(arg[4], 16))
    local r = runtime.BitReader.new(raw, #raw)
    local decoded = runtime.getRanged(r, lo, hi)
    local read_bits = r.bits_read
    r:finish()
    scripting_report(string.format("%s %d %d %d", (bytes:gsub(".", function(c) return string.format("%02x", string.byte(c)) end)), bits, decoded, read_bits))
end
'''
MOO_TOKEN = '''
if type(Moo2[entry]) ~= "function" then
    print('{"ok":true,"value":{"missing_export":true}}')
else
    scripting_report(Moo2[entry]({...}))
end
'''

MOO_FOLD = '''
if select("#", ...) == 0 then
    scripting_report("loaded")
else
    local standalone = require("./slot_p04-floats-compressed")
    if type(standalone) ~= "table" or type(standalone.compressed_steps) ~= "function" then
        print('{"ok":true,"value":{"missing_export":true}}')
    else
        local args = {...}
        local results = {}
        for i = 1, #args, 3 do
            local pair = {standalone.compressed_steps(args[i], args[i + 1], args[i + 2])}
            if #pair ~= 2 or type(pair[1]) ~= "number" or type(pair[2]) ~= "number" then
                print('{"ok":true,"value":{"invalid_return":true}}')
                return
            end
            results[#results + 1] = tostring(pair[1])
            results[#results + 1] = tostring(pair[2])
        end
        print('{"ok":true,"value":{"pairs":[' .. table.concat(results, ",") .. ']}}')
    end
end
'''


def _native_recipe(lang, slot):
    """Return build additions and the request-only observer command (from repository root)."""
    if lang not in ("lua2", "moo2"):
        import hook_scripting_ext as ext
        _, build, assets, argv = ext.native_recipe(lang, slot)
        return build, assets, argv
    tag = slot.split("-", 1)[0]
    name = "slot_" + slot.replace("-", "_")
    if lang == "lua2":
        body = f'local runtime = assert(loadfile("assembled-runtime.lua"))()\nlocal entry = "{name}"\n'
        body += REPORT
        if tag in TOKEN_EXAMPLES:
            body += LUA_TOKEN
        elif tag == "p03":
            body += LUA_RANGED
        else:
            body += 'scripting_report("loaded")\n'
        command = ["lua", "scripting-native.lua"]
        assets = [("scripting-native.lua", body)]
        build = ""
    else:
        body = f'\nlocal entry = "{name}"\n' + REPORT
        if tag in TOKEN_EXAMPLES:
            body += MOO_TOKEN
        elif tag == "p04":
            body += MOO_FOLD
        else:
            body += 'scripting_report("loaded")\n'
        command = ["moo", "scripting-native.moo", "-a"]
        assets = [("scripting-tail.moo", body)]
        build = '\n/bin/cat assembled-runtime.moo scripting-tail.moo > scripting-native.moo\n'
    return build, assets, ["/usr/bin/python3", "-I", ".trial-other/scripting-reader.py", *command]


def step(lang, slot):
    access, runtime = _access(lang, slot)
    build, extra, _ = _native_recipe(lang, slot)
    runtime = runtime or 'return ""'
    access += f"\nfunc SprintBenchRuntime() string {{ {runtime} }}\n"
    assets = [("scripting-main.go", _main(lang)), ("scripting-access.go", access),
              ("scripting-reader.py", Path(__file__).with_name("scripting_reader.py").read_text()), *extra]
    script = f'''
cd "${{runtime%/internal/codegen/{lang}/runtime}}"
/bin/mkdir internal/sprintbenchscriptprobe
/bin/cp .trial-other/scripting-main.go internal/sprintbenchscriptprobe/main.go
/bin/cp .trial-other/scripting-access.go internal/codegen/{lang}/zz_sprintbench_script_probe.go
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOWORK=off GOFLAGS=-mod=readonly \
    go build -tags schema_leg_{lang} -o .trial-other/scripting-hook ./internal/sprintbenchscriptprobe
cd .trial-other
./scripting-hook --runtime > assembled-runtime.{EXTENSIONS[lang]}
'''
    return script + build, assets


ROUTE = r"""
import json, os, sys
slot, native, *original = sys.argv[1:]
with open(os.environ["SPRINT_BENCH_REQUEST"], "rb") as source:
    request = json.load(source)
argv = original
if request.get("slot") == slot:
    if request.get("op") == "registered-slot":
        argv = ["./.trial-other/scripting-hook"]
    elif request.get("op") == "assembled-runtime" and native != "[]":
        argv = json.loads(native)
try:
    os.execvp(argv[0], argv)
except FileNotFoundError:
    sys.exit(127)
except PermissionError:
    sys.exit(126)
"""


def launch(lang, slot, original):
    _, _, native = _native_recipe(lang, slot)
    return ["/usr/bin/python3", "-I", "-c", ROUTE, slot, json.dumps(native), *original]
