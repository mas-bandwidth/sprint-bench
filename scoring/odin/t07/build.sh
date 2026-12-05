set -eu
repo="$PWD"
artifact="$repo/.trial-native"
/bin/mkdir "$artifact"
work=$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/native-build.XXXXXXXX")
trap '/bin/rm -rf "$work" "$repo/t07emit"' EXIT
/bin/mkdir "$repo/t07emit" "$work/t07shape" "$work/shape" "$work/shape/t07pilot" \
    "$work/shape/t07shape" "$work/shape/describe" "$work/slot" "$work/slot/main" "$work/slot/runtime"

# The runtime slot, compiled as the brief's trial contract says.
/bin/cp "$repo"/internal/codegen/odin/runtime/*.odin "$work/slot/runtime/"
printf '%s' "$1" > "$work/slot/main/main.odin"
cd "$work/slot"
ODIN_CLANG_PATH=/usr/bin/clang odin build main -out:"$artifact/driver" \
    -extra-linker-flags:--ld-path=/usr/bin/ld

# The emitter: the pilot unit of the checkout and a second unit.
printf '%s' "$2" > "$repo/t07emit/main.go"
printf '%s' "$3" > "$work/t07shape/Depot.schema"
cd "$repo"
go build -tags schema_leg_odin -o "$work/emit" ./t07emit
"$work/emit" "$repo/tables/t07pilot" > "$work/shape/t07pilot/arrays.odin"
"$work/emit" "$work/t07shape" > "$work/shape/t07shape/arrays.odin"
printf '%s' "$4" > "$work/shape/describe/main.odin"
cd "$work/shape"
ODIN_CLANG_PATH=/usr/bin/clang odin build describe -out:"$artifact/describe" \
    -extra-linker-flags:--ld-path=/usr/bin/ld
printf '%s' "$5" > "$artifact/launch.py"
