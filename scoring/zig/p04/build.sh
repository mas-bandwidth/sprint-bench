set -eu
repo="$PWD"
artifact="$repo/.trial-native"
/bin/mkdir "$artifact"
work=$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/native-build.XXXXXXXX")
trap '/bin/rm -rf "$work" "$repo/p04emit"' EXIT
/bin/mkdir "$repo/p04emit" "$work/p04probe" "$work/p04shape" "$work/shape" "$work/slot"

# The runtime slot, compiled as the brief's trial contract says.
/bin/cp "$repo"/internal/codegen/zig/runtime/*.zig "$work/slot/"
cd "$work/slot"
printf '%s' "$1" > main.zig
zig build-exe main.zig -lc -O ReleaseSafe --cache-dir "$work/cache" \
    --global-cache-dir "$work/global-cache" -femit-bin="$artifact/driver"

# The emitter, on two units of the referee's own.
printf '%s' "$2" > "$repo/p04emit/main.go"
printf '%s' "$3" > "$work/p04probe/Probe.schema"
printf '%s' "$4" > "$work/p04shape/Shape.schema"
cd "$repo"
go build -tags schema_leg_zig -o "$work/emit" ./p04emit
"$work/emit" "$work/p04probe" > "$work/shape/p04probe.zig"
"$work/emit" "$work/p04shape" > "$work/shape/p04shape.zig"
cd "$work/shape"
printf '%s' "$5" > describe.zig
zig build-exe describe.zig -lc -O ReleaseSafe --cache-dir "$work/cache" \
    --global-cache-dir "$work/global-cache" -femit-bin="$artifact/describe"
printf '%s' "$6" > "$artifact/launch.py"
