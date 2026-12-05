"""Runner build and launch argv for the qualified Zig and Odin trial slots."""

from pathlib import Path


# Shared, published qualified slots. Provisionally exercised ledgers stay out.
SLOTS = frozenset({
    "p02-int-bits", "p03-ranged-int", "p04-floats-compressed", "p06-strings-bytes",
    "t01-table-scalars", "t04-table-strings-bytes", "t05-table-blobs",
    "t06-table-by-value-pointers", "t07-table-fixed-counted-arrays",
    "t08-table-unbounded-lists", "t09-table-pointer-lists", "t12-table-optionals", "t13-table-unions-table-arms",
    "f01-fixed-form-core", "f03-block-form", "f04-cook-form",
})

# Both phases start at the candidate repo. Keep the compiler's input copies and
# cache outside it so only the small runnable artifact is exported to each case.
_BUILD = r'''set -eu
artifact="$PWD/.trial-native"
/bin/mkdir "$artifact"
work=$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/native-build.XXXXXXXX")
trap '/bin/rm -rf "$work"' EXIT
runtime="$PWD/internal/codegen/$1/runtime"
cd "$work"
if [ "$1" = zig ]; then
    /bin/cp "$runtime"/*.zig .
    printf '%s' "$2" > main.zig
    zig build-exe main.zig -lc -O ReleaseSafe --cache-dir "$work/cache" \
        --global-cache-dir "$work/global-cache" -femit-bin="$artifact/driver"
else
    /bin/mkdir main runtime
    /bin/cp "$runtime"/*.odin runtime/
    printf '%s' "$2" > main/main.odin
    ODIN_CLANG_PATH=/usr/bin/clang odin build main -out:"$artifact/driver" \
        -extra-linker-flags:--ld-path=/usr/bin/ld
fi
if [ -n "$3" ]; then
    printf '%s' "$3" > "$artifact/bridge.py"
fi
'''


def recipe(lang, slot, root):
    """Return two argv lists. Only public adapter sources enter the build."""
    if lang not in ("zig", "odin") or slot not in SLOTS:
        raise ValueError(f"unqualified native trial pair: {lang}/{slot}")

    root = Path(root)
    if (lang, slot) == ("odin", "f04-cook-form"):
        import json
        from case_ledger import ledger_path
        rows = (json.loads(line) for line in ledger_path(root, lang, slot).read_text().splitlines() if line.strip())
        schemas = [row["request"]["input"].get("source") for row in rows
                   if row["request"]["op"] == "generated-layout" and row["request"]["params"].get("unit") == "alternate"]
        if len(schemas) != 1 or not isinstance(schemas[0], str) or not schemas[0].strip():
            raise ValueError("missing alternate Odin F04 schema in pinned ledger")
        adapter = root / "odin" / "f04"
        def source(name): return (adapter / name).read_text(encoding="utf-8")
        main = (root / "odin" / "native-main.odin.in").read_text().replace("run_SLOT", "run_f04")
        build = ["/bin/sh", "-c", source("build.sh"), "odin-f04", main, source("emit.go.txt"),
                 source("describe.odin"), schemas[0], source("route.py")]
        return build, ["/usr/bin/python3", "-I", "./.trial-native/route.py"]
    if lang == "zig" and slot == "p06-strings-bytes":
        adapter = root / "zig" / "p06"
        native = root / "controls" / "native06"
        files = [adapter / "emit.go.txt", native / "main.zig", adapter / "describe.zig",
                 native / "bridge.py", adapter / "launch.py"]
        build = ["/bin/sh", "-c", (adapter / "build.sh").read_text(), "zig-p06",
                 *(path.read_text() for path in files)]
        return build, ["/bin/sh", "-c",
                       'exec /usr/bin/python3 -I ./.trial-native/launch.py < "$SPRINT_BENCH_REQUEST"']
    bridge = ""
    if slot == "p03-ranged-int":
        source = (root / lang / f"driver.{lang}").read_text(encoding="utf-8")
    elif slot == "p06-strings-bytes":
        adapter = root / "controls" / "native06"
        source = (adapter / f"main.{lang}").read_text(encoding="utf-8")
        bridge = (adapter / "bridge.py").read_text(encoding="utf-8")
    elif lang == "zig":
        source = f'pub fn main() !void {{ try @import("slot_{slot}.zig").run(); }}\n'
    else:
        template = (root / "odin" / "native-main.odin.in").read_text(encoding="utf-8")
        source = template.replace("run_SLOT", "run_" + slot.split("-", 1)[0])

    build = ["/bin/sh", "-c", _BUILD, "native-build", lang, source, bridge]
    command = "./.trial-native/driver"
    if bridge:
        command = "/usr/bin/python3 -I ./.trial-native/bridge.py " + command
    launch = ["/bin/sh", "-c", f'exec {command} < "$SPRINT_BENCH_REQUEST"']
    if (lang, slot) == ("odin", "p04-floats-compressed"):
        adapter = root / "controls" / "odin04"
        shape = (adapter / "shape.go.in").read_text(encoding="utf-8")
        routing = (adapter / "route.py").read_text(encoding="utf-8")
        build[2] += r'''
cd "${artifact%/*}"
mkdir "$artifact/shape-src"
printf '%s' "$4" > "$artifact/shape-src/main.go"
printf '%s\n' 'package odin' 'import "github.com/mas-bandwidth/schema/v3/ir"' 'func ObserveP04(u *ir.Unit) error { return emitFloatsCompressed(u) }' > "$artifact/observe.go"
python3 -c 'import json, os, sys; a=sys.argv[1]; json.dump({"Replace":{os.path.abspath("internal/codegen/odin/zz_trial_p04.go"):a+"/observe.go"}}, sys.stdout)' "$artifact" > "$artifact/overlay.json"
go build -overlay "$artifact/overlay.json" -mod=readonly -o "$artifact/shape" ./.trial-native/shape-src
printf '%s' "$5" > "$artifact/route.py"
'''
        build.extend((shape, routing))
        launch = ["/usr/bin/python3", "-I", "./.trial-native/route.py"]
    return build, launch
