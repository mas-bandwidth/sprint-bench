set -eu
repo=$PWD
bin="$repo/.trial-native"
mkdir "$bin"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/runtime" "$work/main" "$work/shape" "$work/read" "$work/alternate" "$bin/src"
cp internal/codegen/odin/runtime/*.odin "$work/runtime/"
printf '%s' "$1" > "$work/main/main.odin"
printf '%s' "$2" > "$bin/src/main.go"
printf '%s' "$3" > "$work/read/main.odin"
printf '%s' "$4" > "$work/alternate/Other.schema"
printf '%s' "$5" > "$bin/route.py"
compile_odin() { ODIN_CLANG_PATH=/usr/bin/clang odin build "$1" -out:"$2" -extra-linker-flags:--ld-path=/usr/bin/ld; }
compile_odin "$work/main" "$bin/driver"
printf '%s\n' 'package odin' 'import "github.com/mas-bandwidth/schema/v3/ir"' 'func ObserveF04Cook(u *ir.Unit) error { return emitCookForm(u) }' > "$work/observe.go"
python3 -c 'import json,os,sys;json.dump({"Replace":{os.path.abspath("internal/codegen/odin/zz_external_f04_observer.go"):sys.argv[1]}},sys.stdout)' "$work/observe.go" > "$work/overlay.json"
go build -overlay "$work/overlay.json" -mod=readonly -o "$work/emit" "./.trial-native/src"
"$work/emit" tables/examples observe > "$bin/hook.json"
for which in original alternate; do
    case "$which" in original) unit=tables/examples ;; alternate) unit="$work/alternate" ;; esac
    "$work/emit" "$unit" > "$work/shape/shape.odin"
    compile_odin "$work/read" "$bin/$which"
done
