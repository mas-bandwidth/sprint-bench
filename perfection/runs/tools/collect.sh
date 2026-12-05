#!/bin/sh
# collect.sh <repo perfection/runs dir> <ssh name of bench A> <ssh name of bench B>: run tabulate.py on each bench over every arm's result files (in the order
# ~/perfect-100/runs/<arm>.order lists them) and the bench's re-scores, and write <dir>/<arm>.tsv with a header.
# Benches are named in the table as "bench A" and "bench B".
set -u
dir=${1:?}; benchA=${2:?}; benchB=${3:?}; tools=$(dirname "$0")
for spec in "agent-dsflash|deepseek-flash|p100-harness v1 (opencode 1.18.20)" \
            "stock-dsflash|deepseek-flash|bench-harness v1 (one completion, no tools)" \
            "agent-dsv4pro|deepseek-v4-pro|p100-harness v1 (opencode 1.18.20)"; do
  arm=${spec%%|*}; rest=${spec#*|}; model=${rest%%|*}; harness=${rest#*|}
  tmp=$(mktemp)
  python3 -c "import sys; sys.path.insert(0, sys.argv[1]); import tabulate; print('\t'.join(tabulate.COLUMNS))" "$tools" > "$tmp"
  for hl in "$benchA|bench A" "$benchB|bench B"; do
    h=${hl%%|*}; label=${hl#*|}
    files=$(ssh -o BatchMode=yes -o ForwardAgent=no "$h" "cd ~/perfect-100/runs 2>/dev/null && [ -f $arm.order ] && paste -sd' ' $arm.order" 2>/dev/null)
    [ -z "$files" ] && continue
    ssh -o BatchMode=yes -o ForwardAgent=no "$h" "cd ~/perfect-100/runs && python3 -I - '$arm' '$label' '$model' '$harness' $files --rescore ~/perfect-100/rescore/rescore.jsonl" < "$tools/tabulate.py" >> "$tmp" || { echo "tabulate failed on $label for $arm" >&2; rm -f "$tmp"; exit 1; }
  done
  if [ "$(wc -l < "$tmp")" -gt 1 ]; then mv "$tmp" "$dir/$arm.tsv"; else rm -f "$tmp"; fi
done
