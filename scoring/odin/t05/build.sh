cd "${artifact%/*}"
mkdir -p "$artifact/source" "$artifact/input" "$work/consumer/main" "$work/consumer/emitted"
printf '%s' "$4" > "$artifact/observe.go"
printf '%s' "$5" > "$artifact/source/main.go"
printf '%s' "$6" > "$work/consumer/main/main.odin"
printf '%s' "$7" > "$artifact/route.py"
printf '%s' "$8" > "$artifact/input/Changed.schema"
cp tables/blobs/Assets.schema "$artifact/input/Assets.schema"
python3 -I -c 'import json,os,sys; json.dump({"Replace":{os.path.abspath("internal/codegen/odin/zz_t05_observer.go"):sys.argv[1]}},sys.stdout)' "$artifact/observe.go" > "$work/overlay.json"
GOTOOLCHAIN=local GOPROXY=off CGO_ENABLED=0 go build -tags schema_leg_odin -mod=readonly -overlay "$work/overlay.json" -o "$artifact/producer" ./.trial-native/source
for unit in Assets Changed; do
    "$artifact/producer" emit "$artifact/input/$unit.schema" > "$work/consumer/emitted/blob.odin"
    ODIN_CLANG_PATH=/usr/bin/clang odin build "$work/consumer/main" -out:"$artifact/members-$unit" -extra-linker-flags:--ld-path=/usr/bin/ld
done
