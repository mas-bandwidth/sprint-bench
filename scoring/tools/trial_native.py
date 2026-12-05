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
    if lang == "odin" and slot == "t07-table-fixed-counted-arrays":
        # The card asks for a runtime slot and an emitter: build both, and let
        # the launcher route each request to the one it names.
        adapter = root / "odin" / "t07"
        template = (root / "odin" / "native-main.odin.in").read_text(encoding="utf-8")
        main = template.replace("run_SLOT", "run_t07")
        texts = [(adapter / name).read_text(encoding="utf-8")
                 for name in ("emit.go.txt", "Depot.schema", "describe.odin", "launch.py")]
        build = ["/bin/sh", "-c", (adapter / "build.sh").read_text(encoding="utf-8"),
                 "odin-t07-build", main, *texts]
        return build, ["/bin/sh", "-c", "exec /usr/bin/python3 -I ./.trial-native/launch.py"]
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
    return build, launch
