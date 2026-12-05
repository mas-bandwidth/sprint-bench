#!/bin/sh
# prove-base.sh <lang>...: for one card of each language, ./run.sh <card> <empty dir> must give verdict fail (BASE red).
. "$HOME/perfect-100/tools/env.sh"
cd "$P100/sprint-bench" || exit 2
mkdir -p "$P100/proof" "$TMPDIR"; empty="$P100/proof/empty"; rm -rf "$empty"; mkdir -p "$empty"
for lang in "$@"; do
  card=$(ls cards/$lang/*.md | head -1)
  python3 scoring/toolchains.py check "$lang"
  ./run.sh "$card" "$empty" > "$P100/proof/$lang.log" 2>&1
  echo "$lang $(tail -1 "$P100/proof/$lang.log")"
done
