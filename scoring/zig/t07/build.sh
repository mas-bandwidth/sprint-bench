set -eu
repo="$PWD"
artifact="$repo/.trial-native"
/bin/mkdir "$artifact"
work=$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/native-build.XXXXXXXX")
trap '/bin/rm -rf "$work" "$repo/t07emit"' EXIT
/bin/mkdir "$repo/t07emit" "$work/t07shape" "$work/shape" "$work/slot"

# The runtime slot, compiled as the brief's trial contract says.
/bin/cp "$repo"/internal/codegen/zig/runtime/*.zig "$work/slot/"
cd "$work/slot"
printf '%s' "$1" > main.zig
zig build-exe main.zig -lc -O ReleaseSafe --cache-dir "$work/cache" \
    --global-cache-dir "$work/global-cache" -femit-bin="$artifact/driver"

# The emitter: the pilot unit of the checkout and a second unit.
printf '%s' "$2" > "$repo/t07emit/main.go"
printf '%s' "$3" > "$work/t07shape/Depot.schema"
cd "$repo"
go build -tags schema_leg_zig -o "$work/emit" ./t07emit
"$work/emit" "$repo/tables/t07pilot" > "$work/shape/t07pilot.zig"
"$work/emit" "$work/t07shape" > "$work/shape/t07shape.zig"
cd "$work/shape"
printf '%s' "$4" > describe.zig
zig build-exe describe.zig -lc -O ReleaseSafe --cache-dir "$work/cache" \
    --global-cache-dir "$work/global-cache" -femit-bin="$artifact/describe"
printf '%s' "$5" > "$artifact/launch.py"
