"""Observe generated GDScript packet reads and writes through the public API."""
GENERATOR_INPUT = r'''
import json
import os
from pathlib import Path
import re

q = json.loads(Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes())
if q["op"] in ("field-read", "field-write"):
    params = q["params"]
    layout = params["layout"]
    if layout in ("float32", "float64"):
        declaration = layout
    elif layout == "compressed_float":
        values = [params[k] for k in ("min", "max", "resolution")]
        decimal = r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?"
        if not all(isinstance(v, str) and len(v) <= 40 and re.fullmatch(decimal, v) for v in values):
            raise ValueError("invalid decimal in probe declaration")
        declaration = "float32 | min = %s, max = %s, resolution = %s" % tuple(values)
    else:
        raise ValueError("invalid field kind")
    unit = Path("unit")
    unit.mkdir()
    (unit / "FloatTrial.schema").write_text("package trial\n\ntype Probe {\n value " + declaration + "\n}\n")
'''

OBSERVE = '''extends SceneTree
const Unit = preload("res://FloatTrial.gd")
const Reader = preload("res://schema_bit_reader.gd")
const Writer = preload("res://schema_bit_writer.gd")

func _init() -> void:
    var q = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("SPRINT_BENCH_REQUEST")))
    print(JSON.stringify(observe(q)))
    quit()

func observe(q: Dictionary) -> Dictionary:
    var value = Unit.NewProbe()
    var wide: bool = q.params.layout == "float64"
    if q.op == "field-read":
        var reader := Reader.new(str(q.input.bytes).hex_decode())
        if not Unit.ReadProbe(reader, value):
            return {"ok": false, "reason": reader.reason}
        var out := PackedByteArray()
        out.resize(8 if wide else 4)
        if wide:
            out.encode_double(0, value.value)
        else:
            out.encode_float(0, value.value)
        out.reverse()
        return {"ok": true, "value": {"bits": out.hex_encode()}}
    var raw := str(q.input.bits).hex_decode()
    raw.reverse()
    value.value = raw.decode_double(0) if wide else raw.decode_float(0)
    var writer := Writer.new()
    if not Unit.WriteProbe(writer, value):
        return {"ok": false, "reason": "invalid_value"}
    return {"ok": true, "value": {"bytes": writer.finish().hex_encode(), "bits": writer.bit_index}}
'''

def recipe(build, surface, godot):
    build += """/bin/cp internal/codegen/gdscript/runtime/*.gd .trial-gd/
printf '%s' "$1" > .trial-gd/main.gd
printf '%s' "$2" > .trial-gd/probe.py
printf '%s' "$3" > .trial-gd/observe.gd
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -tags schema_leg_gdscript -o .trial-gd/generator ./cmd/schema
"""
    launch = """set -eu
cd .trial-gd
/usr/bin/python3 -I probe.py
if [ -d unit ]; then
    ./generator generate --lang gdscript --out emitted unit >&2
    /bin/cp observe.gd emitted/main.gd
    /bin/cp project.godot emitted/
    cd emitted
fi
""" + godot
    return ["/bin/sh","-c",build,"gd-p04-build",surface,GENERATOR_INPUT,OBSERVE], ["/bin/sh","-c",launch]
