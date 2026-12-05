set -eu
dest="$PWD/.trial-native"
module="$PWD"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$dest" "$module/p06emit"
printf '%s' "$1" > "$module/p06emit/main.go"
go build -mod=readonly -o "$dest/emit" ./p06emit
cp "$module"/internal/codegen/zig/runtime/*.zig "$tmp/"
cd "$tmp"
printf '%s' "$2" > main.zig
zig build-exe main.zig -lc -O ReleaseSafe --cache-dir "$tmp/cache" \
    --global-cache-dir "$tmp/global-cache" -femit-bin="$dest/driver"
printf '%s' "$3" > "$dest/describe.zig"
printf '%s' "$4" > "$dest/bridge.py"
printf '%s' "$5" > "$dest/launch.py"
