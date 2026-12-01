#!/usr/bin/env bash
set -euo pipefail
lang=$1
candidate=$2
slot=$3
referee=$4
scratch=$5
build="$scratch/build"
art="$scratch/artifact"
mkdir -p "$build" "$art"
src="$candidate/internal/codegen/$lang/runtime"
if [[ $lang == zig ]]; then
  cp "$src"/*.zig "$build/"
  cp "$referee/controls/native06/main.zig" "$build/main.zig"
  run_in_candidate_wall "$build" zig build-exe main.zig -lc -O ReleaseSafe -femit-bin=driver
else
  mkdir "$build/runtime" "$build/main"
  cp "$src"/*.odin "$build/runtime/"
  cp "$referee/controls/native06/main.odin" "$build/main/main.odin"
  run_in_candidate_wall "$build" odin build main -out:driver
fi
[[ -f "$build/driver" && ! -L "$build/driver" ]]
install -m 0555 "$build/driver" "$art/driver"
cp "$referee/controls/native06/bridge.py" "$art/"
cat > "$scratch/launch" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
art=$1
sandbox=$2
dir=$(mktemp -d "${3}/case.XXXXXXXX")
trap 'rm -rf "$dir"' EXIT
cd "$dir"
args=(--net-deny --write "$dir" --read "$art")
if [[ ${NOVA_SANDBOX_HAS_MINIMAL:-0} == 1 ]]; then
  args+=(--system-roots minimal)
fi
"$sandbox" "${args[@]}" -- /usr/bin/python3 -I "$art/bridge.py" "$art/driver"
SH
chmod 700 "$scratch/launch"
python3 "$referee/tools/compare_cases.py" "$slot" "$referee/cases/$slot.jsonl" -- "$scratch/launch" "$art" "$NOVA_SANDBOX_BIN" "$scratch"
