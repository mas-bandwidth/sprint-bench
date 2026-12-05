#!/bin/sh
# harness-check.sh <mode> <lang>...: export the first card of each language to a fresh tree and run harness.sh in
# P100_MODE=<mode> (walltest: the wall only; gatetest: the card's DONE-WHEN inside the agent's wall, on BASE).
. "$HOME/perfect-100/tools/env.sh"
mode=$1; shift
cd "$P100/sprint-bench" || exit 2
for lang in "$@"; do
  card=$(ls cards/$lang/*.md | head -1)
  d=$(mktemp -d "$TMPDIR/hc-XXXXXX")
  python3 -c 'import sys; sys.path.insert(0, "scoring"); import run_card; from pathlib import Path
m = run_card.parse_card(Path(sys.argv[1])); run_card.schema_export(m["base_sha"], m["language"], Path(sys.argv[2]))' "$card" "$d/candidate"
  out=$(cd "$d/candidate" && P100_ARM=check P100_MODEL=deepseek-flash P100_MODE=$mode "$P100/tools/harness.sh" < "$P100/sprint-bench/$card" 2>&1; echo "exit=$?")
  echo "$lang $(echo $out | tr '\n' ' ')"
  [ "$mode" = gatetest ] && tail -3 "$P100/logs/check/"*"$(basename "$card" .md | head -c0)"*.gatetest 2>/dev/null | tail -0
  rm -rf "$d"
done
