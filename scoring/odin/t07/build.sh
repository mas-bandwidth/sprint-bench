set -eu
repo="$PWD"
artifact="$repo/.trial-native"
/bin/mkdir "$artifact"
work=$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/native-build.XXXXXXXX")
trap '/bin/rm -rf "$work" "$repo/t07emit"' EXIT
/bin/mkdir "$repo/t07emit" "$work/depot" "$work/slot" "$work/slot/main" "$work/slot/runtime"

# The runtime slot, compiled as the brief's trial contract says.
/bin/cp "$repo"/internal/codegen/odin/runtime/*.odin "$work/slot/runtime/"
printf '%s' "$1" > "$work/slot/main/main.odin"
cd "$work/slot"
ODIN_CLANG_PATH=/usr/bin/clang odin build main -out:"$artifact/driver" \
    -extra-linker-flags:--ld-path=/usr/bin/ld

# The emitter: the pilot unit of the checkout and a second unit.
printf '%s' "$2" > "$repo/t07emit/main.go"
printf '%s' "$3" > "$work/depot/Depot.schema"
cd "$repo"
go build -tags schema_leg_odin -o "$work/emit" ./t07emit
# Each unit's emitted file is its own package, read by its own describe build.
for unit in t07pilot t07shape; do
    /bin/mkdir "$work/$unit" "$work/$unit/unit" "$work/$unit/describe"
    if [ "$unit" = t07pilot ]; then src="$repo/tables/t07pilot"; else src="$work/depot"; fi
    "$work/emit" "$src" > "$work/$unit/unit/arrays.odin"
    printf '%s' "$4" > "$work/$unit/describe/main.odin"
    cd "$work/$unit"
    ODIN_CLANG_PATH=/usr/bin/clang odin build describe -out:"$artifact/describe-$unit" \
        -extra-linker-flags:--ld-path=/usr/bin/ld
done
printf '%s' "$5" > "$artifact/launch.py"
