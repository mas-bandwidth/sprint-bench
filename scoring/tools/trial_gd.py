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


# p06 "roundtrip": the Carrier, observed apart from the runtime surface. The unit
# holds one type with the one field the request names; the generated ReadHolder
# reads the packet and the generated WriteHolder writes the value back. Nothing
# here touches the member, so its GDScript type is the slot's own choice.
_P06_UNIT = r"""
import json, os, re
from pathlib import Path

request = json.loads(Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes())
if request["op"] in ("roundtrip", "read-again"):
    layout, size = request["params"]["layout"], request["params"]["max"]
    if layout not in ("string", "bytes") or not isinstance(size, str) or not re.fullmatch(r"[1-9][0-9]{0,9}", size):
        raise ValueError("invalid field")
    minimum = 2 if layout == "string" else 1
    if not minimum <= int(size) <= 2147483647:
        raise ValueError("field bound outside schema range")
    fields = ("bytes", "next_bytes") if request["op"] == "read-again" else ("bytes",)
    for field in fields:
        if not re.fullmatch(r"(?:[0-9a-f]{2})*", request["input"][field]):
            raise ValueError("invalid packet")
    Path("unit").mkdir()
    Path("unit/Trial.schema").write_text(f"package trial\n\ntype Holder {{\n value {layout}({size})\n}}\n")
"""

_P06_ROUNDTRIP = """extends SceneTree

const Trial = preload("res://Trial.gd")
const BitReader = preload("res://schema_bit_reader.gd")
const BitWriter = preload("res://schema_bit_writer.gd")

func _init() -> void:
\t_run()
\tquit(0)

func _run() -> void:
\tvar request = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("SPRINT_BENCH_REQUEST")))
\tvar holder = Trial.NewHolder()
\tvar reader := BitReader.new(str(request["input"]["bytes"]).hex_decode())
\tif not Trial.ReadHolder(reader, holder):
\t\tprint(JSON.stringify({"ok": false, "reason": "refused"}))
\t\treturn
\tvar value := {}
\tif request["op"] == "read-again":
\t\tvar next_reader := BitReader.new(str(request["input"]["next_bytes"]).hex_decode())
\t\tvalue["accepted"] = Trial.ReadHolder(next_reader, holder)
\tvar writer := BitWriter.new()
\tif not Trial.WriteHolder(writer, holder):
\t\tprint(JSON.stringify({"ok": false, "reason": "refused"}))
\t\treturn
\tvalue["bits"] = writer.bit_index
\tvalue["bytes"] = writer.finish().hex_encode()
\tprint(JSON.stringify({"ok": true, "value": value}))
"""


def recipe(slot, root):
    if slot not in SLOTS:
        raise ValueError(f"unqualified GDScript trial slot: {slot}")
    if slot != "p03-ranged-int":
        main = _SURFACE.replace("SLOT", slot)
        build = _BUILD + '/bin/cp internal/codegen/gdscript/runtime/*.gd .trial-gd/\n'
        # Install the bridge last, even if the candidate runtime has a main.gd.
        build += 'printf \'%s\' "$1" > .trial-gd/main.gd\n'
        if slot == "p06-strings-bytes":
            build += """printf '%s' "$2" > .trial-gd/unit.py
printf '%s' "$3" > .trial-gd/roundtrip.gd
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -tags schema_leg_gdscript -o .trial-gd/generator ./cmd/schema
"""
            launch = """set -eu
cd .trial-gd
/usr/bin/python3 -I unit.py
if [ -d unit ]; then
    ./generator generate --lang gdscript --out emitted unit >&2
    /bin/cp roundtrip.gd emitted/main.gd
    /bin/cp project.godot emitted/
    cd emitted
fi
""" + _GODOT
            return (["/bin/sh", "-c", build, "gd-build", main, _P06_UNIT, _P06_ROUNDTRIP],
                    ["/bin/sh", "-c", launch])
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
