"""Exercise the GDScript compiler and its generated list API in an isolated unit."""

SCHEMA = """package trial
table Batch {
    items []uint8
    samples []uint16
}
"""

MAIN = '''extends SceneTree
const T = preload("res://trialTables.gd")
const Slot = preload("res://slot_t08-table-unbounded-lists.gd")
var calls: Array = []

func record_count(n: int) -> void:
    calls.append(n)

func _init() -> void:
    var req = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("SPRINT_BENCH_REQUEST")))
    var inp: Dictionary = req.input
    var result: Variant
    if req.op == "guard":
        var accepted = Slot.checked_count(int(inp.count), int(inp.width), int(inp.available), int(inp.budget), record_count)
        print(JSON.stringify({"ok": true, "value": {"accepted": accepted, "calls": calls}}))
    elif req.op == "decode":
        result = T.LoadBatch(String(inp.bytes).hex_decode())
        if result.is_ok():
            print(JSON.stringify({"ok": true, "value": {"items": result.value.items, "samples": result.value.samples}}))
        else:
            print(JSON.stringify({"ok": false, "reason": "wire_damaged"}))
    else:
        var v = T.NewBatch()
        for n in inp.items:
            v.items.append(int(n))
        for n in inp.samples:
            v.samples.append(int(n))
        result = T.SaveBatch(v)
        if result.is_ok():
            print(JSON.stringify({"ok": true, "value": {"bytes": result.value.hex_encode(), "bits": 8 * result.value.size()}}))
        else:
            print(JSON.stringify({"ok": false, "reason": "invalid_value"}))
    quit(0)
'''


GENERATE = """package main

import (
    "log"
    "os"
    "path/filepath"

    "github.com/mas-bandwidth/schema/v3/compiler"
    "github.com/mas-bandwidth/schema/v3/internal/codegen/gdscript"
)

func main() {
    unit, err := compiler.New().Load([]string{".trial-gd/unit/Batch.schema"})
    if err != nil { log.Fatal(err) }
    files, err := gdscript.Generate(unit)
    if err != nil { log.Fatal(err) }
    for name, data := range files {
        if err := os.WriteFile(filepath.Join(".trial-gd/emitted", name), data, 0600); err != nil { log.Fatal(err) }
    }
}
"""


def recipe(godot):
    build = """set -eu
mkdir -p .trial-gd/unit .trial-gd/emitted
printf '%s' "$1" > .trial-gd/unit/Batch.schema
printf '%s' "$3" > .trial-gd/generate.go
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go run -tags schema_leg_gdscript .trial-gd/generate.go >&2
cd .trial-gd
printf 'config_version=5\\n' > emitted/project.godot
printf '%s' "$2" > emitted/main.gd
"""
    return (["/bin/sh", "-c", build, "gd-list-build", SCHEMA, MAIN, GENERATE],
            ["/bin/sh", "-c", "set -eu\ncd .trial-gd/emitted\n" + godot])
