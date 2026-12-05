#!/bin/sh
# runarm.sh <arm> <model> <width> <out-name> <langs|@cardsfile>
#   arm agent-*: bench.py with --harness-command harness.sh (opencode in nova-sandbox, through the key proxy)
#   arm stock-*: bench.py's stock harness (bench-harness v1), its "key" being the sweep token, through the key proxy
# Every arm: --card-timeout 0 (no time limit), --keep-candidates ~/perfect-100/keep/<arm>, results in
# ~/perfect-100/runs/<out-name>.json and .json.jsonl. <langs> is a comma-separated language list; @file is a file
# of language/feature card names, one per line (used for re-runs after an infrastructure hold).
set -u
arm=$1; model=$2; width=$3; out=$4; sel=$5
. "$HOME/perfect-100/tools/env.sh"
cd "$P100/sprint-bench" || exit 2
mkdir -p "$P100/runs" "$P100/keep/$arm" "$P100/logs/$arm" "$TMPDIR"
case "$sel" in
  @*) cards=$(paste -sd, "${sel#@}") ;;
  *) cards=$(for l in $(echo "$sel" | tr , ' '); do for c in cards/$l/*.md; do f=${c#cards/}; echo "${f%.md}"; done; done | paste -sd,) ;;
esac
export P100_ARM=$arm P100_MODEL=$model P100_RUN=$out
case "$arm" in
  agent-*) set -- --harness-command "$P100/tools/harness.sh" ;;
  stock-*) P100_KEY="$(cat "$P100/private/proxy.token"):$arm"; export P100_KEY; set -- ;;
  *) echo "unknown arm kind: $arm" >&2; exit 2 ;;
esac
exec python3 bench.py --width "$width" --api openai --base-url "http://127.0.0.1:47641" --model "$model" \
  --api-key-env P100_KEY --card-timeout 0 --keep-candidates "$P100/keep/$arm" --out "$P100/runs/$out.json" \
  --cards "$cards" "$@"
