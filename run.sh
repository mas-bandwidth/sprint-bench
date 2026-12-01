#!/bin/sh
# Run one sprint-card end to end: export its pinned schema BASE, overlay a
# solution, run the card's DONE-WHEN gate, then score it against the full
# case ledger. --diagnose adds per-case detail on a red referee. See README.md.
exec python3 "$(dirname "$0")/scoring/run_card.py" "$@"
