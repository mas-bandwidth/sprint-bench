"""Public Godot adapters for the runner's build-once/case protocol."""

import importlib.util
from pathlib import Path
import tempfile

SLOTS = {
    "p02-int-bits", "p03-ranged-int", "p04-floats-compressed", "p06-strings-bytes",
    "t01-table-scalars", "t04-table-strings-bytes", "t05-table-blobs",
    "t06-table-by-value-pointers", "t07-table-fixed-counted-arrays",
    "t08-table-unbounded-lists", "t09-table-pointer-lists", "t12-table-optionals", "t13-table-unions-table-arms",
    "f01-fixed-form-core", "f03-block-form", "f04-cook-form",
}

_SURFACE = '''extends SceneTree
const Slot = preload("res://slot_SLOT.gd")

func _init() -> void:
    var request = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("SPRINT_BENCH_REQUEST")))
    var result = Slot.surface("trial_observe", [request])
    if result is Dictionary:
        print(JSON.stringify(result))
    elif result != null:
        print('{"ok":false,"reason":"unimplemented"}')
    quit(0)
'''

_GODOT = '''godot=$(command -v godot || command -v Godot)
exec "$godot" --headless --no-header --audio-driver Dummy --path . --script res://main.gd'''
_BUILD = """set -eu
/bin/mkdir .trial-gd
printf 'config_version=5\\n' > .trial-gd/project.godot
"""

# Each launch receives only its own bounds. Build the compiler once; use its
# public generate command on this one declaration inside the observation wall.
# Check the bounds before interpolation into schema syntax.
_UNIT = '''
import json, os, re
from pathlib import Path

bounds = json.loads(Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes())["params"]
if set(bounds) != {"min", "max"} or any(
    not isinstance(value, str) or not re.fullmatch(r"0|-?[1-9][0-9]*", value)
    for value in bounds.values()
):
    raise ValueError("invalid integer bounds")
low, high = int(bounds["min"]), int(bounds["max"])
if not -(1 << 63) <= low <= high < (1 << 63):
    raise ValueError("bounds outside int64")
default = max(low, min(0, high))
Path("unit").mkdir()
Path("unit/Trial.schema").write_text(
    f"package trial\\n\\ntype R_0_1 {{\\n value int64 = {default} | min = {low}, max = {high}\\n}}\\n"
)
'''


# Observation of the Go hook, independently of the Godot runtime.
_T07_CARRIER = """package main
import (
    "encoding/json"
    "os"
    "github.com/mas-bandwidth/schema/v3/internal/codegen/gdscript"
)
func main() {
    ready := false
    for _, slot := range gdscript.Slots {
        if slot.ID == "t07-table-fixed-counted-arrays" {
            carrier, err := slot.Carry()
            if err == nil && carrier != nil {
                codec, ok := carrier.Table["table:array"]
                ready = ok && codec.Default != nil
            }
            break
        }
    }
    if err := json.NewEncoder(os.Stdout).Encode(map[string]any{"ok": true, "value": ready}); err != nil {
        panic(err)
    }
}
"""

# The registered t07 carrier, observed inside the candidate's own gdscript
# package through a trusted overlay file (no API is added to the candidate's
# files). It calls the slot's Carry and the table:array Default on the two
# array fields of the referee's copy of the public Basket declaration.
_T07_OBSERVER = """package gdscript

import (
    "os"
    "path/filepath"
    "strings"

    "github.com/mas-bandwidth/schema/v3/ir"
)

// TrialSlotCarrier reports the registration and what its Default answers.
func TrialSlotCarrier(unit *ir.Unit) map[string]bool {
    state := map[string]bool{
        "registered": false, "returned_success": false, "default_callable": false,
        "items_default_expression": false, "slots_default_expression": false,
    }
    for _, slot := range Slots {
        if slot.ID != "t07-table-fixed-counted-arrays" {
            continue
        }
        state["registered"] = true
        if slot.Carry == nil {
            return state
        }
        carrier, err := slot.Carry()
        if err != nil || carrier == nil {
            return state
        }
        state["returned_success"] = true
        codec, exists := carrier.Table["table:array"]
        if !exists || codec.Default == nil {
            return state
        }
        state["default_callable"] = true
        module := &Module{Unit: unit}
        for _, field := range unit.Tables["Basket"].Fields {
            if field.Name != "items" && field.Name != "slots" {
                continue
            }
            state[field.Name+"_default_expression"] = strings.TrimSpace(codec.Default(module, field)) != ""
        }
        return state
    }
    return state
}

// TrialBasketDefaultModule emits Basket's two array members through the
// registered Default in their ordinary table module, beside the runtime.
// Basket's scalar label belongs to another slot and is left out.
func TrialBasketDefaultModule(unit *ir.Unit, dir string) (string, error) {
    carrier, err := SlotCarrier("t07-table-fixed-counted-arrays")
    if err != nil || carrier == nil {
        return "missing-carrier", nil
    }
    codec, ok := carrier.Table["table:array"]
    if !ok || codec.Default == nil {
        return "missing-default", nil
    }
    basket := unit.Tables["Basket"]
    arrays := make([]*ir.Field, 0, 2)
    for _, f := range basket.Fields {
        if f.Name == "items" || f.Name == "slots" {
            arrays = append(arrays, f)
        }
    }
    if len(arrays) != 2 {
        return "", os.ErrInvalid
    }
    saved := basket.Fields
    basket.Fields = arrays
    defer func() { basket.Fields = saved }()
    module := &Module{Unit: unit}
    module.emitTables()
    for name, data := range Runtime() {
        if err := os.WriteFile(filepath.Join(dir, name), data, 0600); err != nil {
            return "", err
        }
    }
    return "emitted", os.WriteFile(filepath.Join(dir, TableModuleName(unit)+".gd"), []byte(module.b.String()), 0600)
}
"""

_T07_OBSERVE_MAIN = """package main

import (
    "encoding/json"
    "fmt"
    "os"

    "github.com/mas-bandwidth/schema/v3/compiler"
    "github.com/mas-bandwidth/schema/v3/internal/codegen/gdscript"
)

func main() {
    unit, err := compiler.New().Load([]string{os.Args[1]})
    if err != nil || unit == nil || unit.Tables["Basket"] == nil {
        fmt.Fprintln(os.Stderr, "could not load the Basket declaration", err)
        os.Exit(125)
    }
    if len(os.Args) == 2 {
        if err := json.NewEncoder(os.Stdout).Encode(map[string]any{"ok": true, "value": gdscript.TrialSlotCarrier(unit)}); err != nil {
            panic(err)
        }
        return
    }
    status, err := gdscript.TrialBasketDefaultModule(unit, os.Args[2])
    if err != nil {
        fmt.Fprintln(os.Stderr, "default module preparation failed", err)
        os.Exit(125)
    }
    fmt.Println(status)
}
"""

# Construct a fresh Basket from the emitted module and report each array's
# typed live elements (JSON alone drops the int/float distinction). Storage is
# the slot's choice: a plain array, or a {"count", "items"} capacity whose
# live prefix is its count, are both read as the elements they hold.
_T07_READ = """extends SceneTree

func live(value: Variant) -> Variant:
    if value is Dictionary and value.size() == 2 and value.has("count") and value.has("items"):
        var count: Variant = value["count"]
        var items: Variant = value["items"]
        if typeof(count) == TYPE_INT and (items is Array or items is PackedInt32Array or items is PackedInt64Array) and count >= 0 and count <= items.size():
            return items.slice(0, count)
    return value

func observe(stored: Variant) -> Dictionary:
    var value: Variant = live(stored)
    var result := {"type": type_string(typeof(value))}
    if value is Array or value is PackedInt32Array or value is PackedInt64Array:
        result["type"] = "integer-sequence"
        var elements: Array = []
        for element in value:
            if typeof(element) == TYPE_INT:
                elements.append(str(element))
            else:
                elements.append({"type": type_string(typeof(element))})
        result["elements"] = elements
    return result

func _init() -> void:
    var compiled: Script = load("res://t07pilotTables.gd")
    if compiled == null or not compiled.can_instantiate() or not compiled.has_method("NewBasket"):
        printerr("default module did not compile")
        quit(1)
        return
    var instance: Variant = compiled.call("NewBasket")
    if instance == null:
        printerr("generated constructor did not return a Basket")
        quit(1)
        return
    print(JSON.stringify({"ok": true, "value": {"items": observe(instance.get("items")), "slots": observe(instance.get("slots"))}}))
    quit()
"""

_T07_SELECT = """
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
req = json.loads(Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes())
op = req.get("op")
if op == "carrier":
    os.execv("./carrier", ["./carrier"])
if op == "registered-slot":
    os.execv("./observe", ["./observe", "Basket.schema"])
godot = os.environ.get("GODOT") or shutil.which("godot") or shutil.which("Godot")
if not godot or not os.path.isfile(godot):
    raise SystemExit(127)
if not os.access(godot, os.X_OK):
    raise SystemExit(126)
if op != "carrier-default-values":
    os.execv(godot, [godot, "--headless", "--no-header", "--audio-driver", "Dummy",
                     "--path", ".", "--script", "res://main.gd"])


def run(argv, **kw):
    try:
        return subprocess.run(argv, check=True, **kw)
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode if e.returncode >= 0 else 128 - e.returncode)


with tempfile.TemporaryDirectory() as folder:
    status = run(["./observe", "Basket.schema", folder], stdout=subprocess.PIPE).stdout.strip()
    if status in (b"missing-carrier", b"missing-default"):
        print(json.dumps({"ok": True, "value": {"status": status.decode()}}))
        sys.exit(0)
    if status != b"emitted":
        print("default emitter did not report completion", file=sys.stderr)
        sys.exit(1)
    Path(folder, "project.godot").write_text("config_version=5\\n")
    shutil.copyfile("read.gd", Path(folder, "read.gd"))
    # Forward the reply only after Godot finished without a script error; a
    # default that does not compile leaves no record (never a guessed answer).
    with tempfile.TemporaryFile() as diagnostics, tempfile.TemporaryFile() as output:
        run([godot, "--headless", "--no-header", "--audio-driver", "Dummy", "--path", folder,
             "--script", "res://read.gd"], stdout=output, stderr=diagnostics)
        diagnostics.seek(0)
        for line in diagnostics:
            if b"SCRIPT ERROR:" in line or b"Failed to load script" in line:
                print("Godot could not evaluate the generated default", file=sys.stderr)
                sys.exit(1)
        output.seek(0)
        shutil.copyfileobj(output, sys.stdout.buffer)
"""


def recipe(slot, root):
    if slot == "t05-table-blobs":
        spec = importlib.util.spec_from_file_location("gd_t05", root / "tools/gd_t05.py")
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        return adapter.recipe(_BUILD, _SURFACE.replace("SLOT", slot), _GODOT)
    if slot not in SLOTS:
        raise ValueError(f"unqualified GDScript trial slot: {slot}")
    if slot == "t08-table-unbounded-lists":
        spec = importlib.util.spec_from_file_location("gd_t08", root / "tools/gd_t08.py")
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        return adapter.recipe(_GODOT)
    if slot != "p03-ranged-int":
        main = _SURFACE.replace("SLOT", slot)
        build = _BUILD + '/bin/cp internal/codegen/gdscript/runtime/*.gd .trial-gd/\n'
        # Install the bridge last, even if the candidate runtime has a main.gd.
        build += 'printf \'%s\' "$1" > .trial-gd/main.gd\n'
        if slot == "t07-table-fixed-counted-arrays":
            build += """printf '%s' "$2" > .trial-gd/carrier.go
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -tags schema_leg_gdscript -o .trial-gd/carrier .trial-gd/carrier.go
extra="$PWD/internal/codegen/gdscript/zz_trial_t07_observer.go"
if [ -e "$extra" ]; then echo "observer source path occupied" >&2; exit 125; fi
/bin/mkdir .trial-gd/observe-src
printf '%s' "$3" > .trial-gd/observe-src/observer.go
printf '%s' "$4" > .trial-gd/observe-src/main.go
printf '%s' "$5" > .trial-gd/read.gd
printf '%s' "$6" > .trial-gd/Basket.schema
printf '{"Replace":{"%s":"%s"}}' "$extra" "$PWD/.trial-gd/observe-src/observer.go" > .trial-gd/observe-src/overlay.json
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -tags schema_leg_gdscript -overlay .trial-gd/observe-src/overlay.json -o .trial-gd/observe ./.trial-gd/observe-src/main.go
"""
            basket = (Path(root) / "jvm/t07/Basket.schema").read_text(encoding="utf-8")
            launch = 'set -eu\ncd .trial-gd\nexec /usr/bin/python3 -I -c "$1"'
            return (["/bin/sh", "-c", build, "gd-build", main, _T07_CARRIER, _T07_OBSERVER,
                     _T07_OBSERVE_MAIN, _T07_READ, basket],
                    ["/bin/sh", "-c", launch, "gd-case", _T07_SELECT])
        return (["/bin/sh", "-c", build, "gd-build", main],
                ["/bin/sh", "-c", "set -eu\ncd .trial-gd\n" + _GODOT])

    # Reuse the qualified p03 bridge's signed-integer handling and calls to the
    # generated API. The placeholder chooses a public type name for every case.
    spec = importlib.util.spec_from_file_location("gd_p03_public_bridge", root / "gdscript/judge.py")
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    with tempfile.TemporaryDirectory() as directory:
        main = adapter.build_unit_and_main(
            [(b'{"params":{"min":"0","max":"1"}}', None)], Path(directory), None)
    main = main.replace('"res://inputs/request.json"', 'OS.get_environment("SPRINT_BENCH_REQUEST")')
    main = main.replace('str(params["min"]) + ":" + str(params["max"])', '"0:1"')
    build = _BUILD + """printf '%s' "$1" > .trial-gd/main.gd
printf '%s' "$2" > .trial-gd/unit.py
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -tags schema_leg_gdscript -o .trial-gd/generator ./cmd/schema
"""
    launch = """set -eu
cd .trial-gd
/usr/bin/python3 -I unit.py
./generator generate --lang gdscript --out emitted unit >&2
/bin/cp main.gd project.godot emitted/
cd emitted
""" + _GODOT
    return ["/bin/sh", "-c", build, "gd-build", main, _UNIT], ["/bin/sh", "-c", launch]
