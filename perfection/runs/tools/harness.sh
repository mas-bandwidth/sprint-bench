#!/bin/sh
# perfect-100 agent harness ("p100-harness v1"), for bench.py --harness-command. bench.py runs it once per card with
# the candidate tree as the current directory and the card text on stdin; exit 0 means an attempt was made and the
# tree is scored, any other exit is a hold (nothing scored).
#
# The model is opencode 1.18.20 (`opencode run --model deepseek/$P100_MODEL`), run inside nova-sandbox: it reads the
# system roots, the SDK and opencode's own directory; it writes only the candidate tree and its own job directory; its
# only network is the key proxy (127.0.0.1:47641, an ssh reverse forward to the coordinating machine). It holds the sweep's token,
# never a provider key. There is NO time limit anywhere in this script: an attempt runs until the model stops.
#
# Exits: 0 attempt made; 90 deferred to another run of the arm (no attempt); 96 the wall test did not pass; 95 the attempt's model calls did not complete (no completed
# call, or its last call did not answer 200: an infrastructure hold, e.g. the spend cap's 402); 94 opencode reported an
# error event (e.g. the proxy unreachable mid-attempt) or did not end on a finished step; else opencode's own exit.
set -u
P100="$HOME/perfect-100"; PORT=47641
arm=${P100_ARM:?}; model=${P100_MODEL:?}
CAND=$(pwd -P)
card=$(cat)
tag=$(printf '%s\n' "$card" | awk -F': ' '/^language:/{l=$2} /^slot:/{s=$2} END{print l"_"s}')
# a card handed to another run of this arm (runs/deferred-<arm>.tags, one <language>_<slot> per line) is not attempted
# by the arm's first run: no model call, no job directory touched; exit 90 and the table drops the row (not an attempt)
if [ -z "${P100_RUN:-}" ] && [ -f "$P100/runs/deferred-$arm.tags" ] && grep -qx "$tag" "$P100/runs/deferred-$arm.tags"; then
  echo "deferred: this card's attempt runs in $(cat "$P100/runs/deferred-$arm.run" 2>/dev/null)" >&2; exit 90
fi
LOGS="$P100/logs/$arm"; J="$P100/agents/$arm/$tag"
mkdir -p "$LOGS"; rm -rf "$J"; mkdir -p "$J/home/.config" "$J/home/.cache" "$J/home/.state" "$J/tmp" "$J/data" && chmod 700 "$J" || exit 97
label="$arm/$tag"
token=$(cat "$P100/private/proxy.token") || exit 97
printf 'You are working in a repository checkout (the current directory). Implement the task below by editing the files it names, run its DONE-WHEN command to check your work, and stop when it passes. Do not touch other files.\n\n%s\n' "$card" > "$LOGS/$tag.prompt"
OC=$(readlink -f "$HOME/.local/bin")
NS=$(readlink -f "$(command -v nova-sandbox)")
SDKR=$(readlink -f "$SDK")
E=""
for k in JAVA_HOME JUNIT_CONSOLE GODOT GOOSE GOOSE_STDLIB LOBSTER GOROOT DOTNET_ROOT COURSIER_CACHE COURSIER_MODE \
         DOTNET_CLI_TELEMETRY_OPTOUT DOTNET_NOLOGO DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER MSBUILDDISABLENODEREUSE UseSharedCompilation; do
  eval "v=\${$k:-}"; [ -n "$v" ] && E="$E --env $k"
done
R=""; [ -n "${COURSIER_CACHE:-}" ] && [ -d "$COURSIER_CACHE" ] && R="--read $(readlink -f "$COURSIER_CACHE")"
export HOME="$J/home" TMPDIR="$J/tmp" XDG_DATA_HOME="$J/data" XDG_CONFIG_HOME="$J/home/.config" XDG_CACHE_HOME="$J/home/.cache" XDG_STATE_HOME="$J/home/.state"
export DOTNET_CLI_HOME="$J/home" NUGET_PACKAGES="$J/home/.nuget/packages" GOCACHE="$J/home/.cache/go-build" GOMODCACHE="$J/home/go/pkg/mod"
export OPENCODE_CONFIG_CONTENT=$(printf '{"$schema":"https://opencode.ai/config.json","permission":{"external_directory":"allow"},"provider":{"deepseek":{"npm":"@ai-sdk/openai-compatible","name":"deepseek","options":{"baseURL":"http://127.0.0.1:%s/v1","apiKey":"%s:%s"},"models":{"deepseek-flash":{},"deepseek-v4-pro":{}}}}}' "$PORT" "$token" "$label")
export GOPROXY=off GOSUMDB=off GOTOOLCHAIN=local GIT_TERMINAL_PROMPT=0 CARGO_NET_OFFLINE=true
export OPENCODE_EXPERIMENTAL_DISABLE_FILEWATCHER=1 OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX=128000
export PATH="$SDKR/bin:/usr/local/bin:/usr/bin:/bin"
wall() { "$NS" --read "$SDKR" --read "$OC" $R --write "$J" --write "$CAND" --net-deny --net-allow "127.0.0.1:$PORT" \
  --env HOME --env PATH --env TMPDIR --env XDG_DATA_HOME --env XDG_CONFIG_HOME --env XDG_CACHE_HOME --env XDG_STATE_HOME \
  --env OPENCODE_CONFIG_CONTENT --env OPENCODE_EXPERIMENTAL_DISABLE_FILEWATCHER --env OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX \
  --env DOTNET_CLI_HOME --env NUGET_PACKAGES --env GOCACHE --env GOMODCACHE \
  --env GOPROXY --env GOSUMDB --env GOTOOLCHAIN --env GIT_TERMINAL_PROMPT --env CARGO_NET_OFFLINE $E -- "$@"; }
# the wall is tested first: the sweep's own directories (checkout, runs, kept trees, token) and ~/.ssh must be unreadable
wall /bin/sh -c 'for d in "$1/perfect-100/sprint-bench" "$1/perfect-100/private" "$1/perfect-100/keep" "$1/perfect-100/runs" "$1/.ssh" "$1/.local/share/nova"; do ls "$d" >/dev/null 2>&1 && echo "readable: $d"; done; ls "$2" >/dev/null 2>&1 || echo "own directory unreadable"; [ "$(curl -s -m 8 -o /dev/null -w %{http_code} http://127.0.0.1:'"$PORT"'/p100/spend)" = 200 ] || echo "proxy unreachable"; echo wall-tested' sh "$(dirname "$P100")" "$CAND" > "$LOGS/$tag.wall" 2>&1
if grep -q -e readable -e unreachable "$LOGS/$tag.wall" || ! grep -qx wall-tested "$LOGS/$tag.wall"; then
  echo "wall test did not pass: $(tr '\n' ' ' < "$LOGS/$tag.wall")" >&2; exit 96
fi
[ "${P100_MODE:-run}" = walltest ] && { echo "wall ok" >&2; exit 0; }
if [ "${P100_MODE:-run}" = gatetest ]; then
  done_when=$(printf '%s\n' "$card" | sed -n 's/^DONE-WHEN: //p' | head -1)
  wall /bin/sh -c "$done_when" > "$LOGS/$tag.gatetest" 2>&1; echo "gate rc=$?" >&2; exit 0
fi
t0=$(date +%s)
wall "$OC/opencode" run --model "deepseek/$model" --format json "$(cat "$LOGS/$tag.prompt")" > "$LOGS/$tag.events.jsonl" 2> "$LOGS/$tag.err" < /dev/null
rc=$?
t1=$(date +%s)
calls=$(curl -s -m 20 "http://127.0.0.1:$PORT/p100/calls/$(printf '%s' "$label" | sed 's|/|%2F|g')")
printf '{"tag":"%s","rc":%s,"start":%s,"end":%s,"seconds":%s,"calls":%s}\n' "$tag" "$rc" "$t0" "$t1" "$((t1 - t0))" "${calls:-null}" >> "$LOGS/cards.jsonl"
rm -rf "$J"
[ "$rc" -ne 0 ] && { echo "opencode exited $rc" >&2; exit "$rc"; }
completed=$(printf '%s' "$calls" | python3 -c 'import json,sys
try:
    d = json.load(sys.stdin); print("ok" if d["completed"] > 0 and d["last_status"] == 200 else "incomplete %s %s" % (d["completed"], d["last_status"]))
except Exception: print("unknown")')
[ "$completed" = ok ] || { echo "model calls did not complete ($completed): infrastructure hold" >&2; exit 95; }
if grep -q '"type":"error"' "$LOGS/$tag.events.jsonl"; then
  echo "opencode reported an error event: $(grep '"type":"error"' "$LOGS/$tag.events.jsonl" | tail -1 | cut -c1-300)" >&2; exit 94
fi
tail -n 1 "$LOGS/$tag.events.jsonl" | grep -q '"type":"step_finish"' || { echo "opencode did not end on a finished step" >&2; exit 94; }
exit 0
