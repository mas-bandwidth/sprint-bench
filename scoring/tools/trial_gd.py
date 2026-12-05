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

_T07_SELECT = """
import json, os, shutil
from pathlib import Path
req = json.loads(Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes())
if req["op"] == "carrier":
    os.execv("./carrier", ["./carrier"])
godot = os.environ.get("GODOT") or shutil.which("godot") or shutil.which("Godot")
if not godot or not os.path.isfile(godot):
    raise SystemExit(127)
if not os.access(godot, os.X_OK):
    raise SystemExit(126)
os.execv(godot, [godot, "--headless", "--no-header", "--audio-driver", "Dummy",
                 "--path", ".", "--script", "res://main.gd"])
"""


def recipe(slot, root):
    if slot not in SLOTS:
        raise ValueError(f"unqualified GDScript trial slot: {slot}")
    if slot == "p04-floats-compressed":
        spec = importlib.util.spec_from_file_location("gd_p04", root / "tools/gd_p04.py")
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        return adapter.recipe(_BUILD, _SURFACE.replace("SLOT", slot), _GODOT)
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
"""
            launch = 'set -eu\ncd .trial-gd\nexec /usr/bin/python3 -I -c "$1"'
            return (["/bin/sh", "-c", build, "gd-build", main, _T07_CARRIER],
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
