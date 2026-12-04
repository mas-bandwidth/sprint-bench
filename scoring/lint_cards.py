#!/usr/bin/env python3
"""Mechanical card lint against each card's pinned BASE (CARD-QUALITY.md, check 1).

  python3 scoring/lint_cards.py [language ...]

For every card: each PATHS entry must be a file in the BASE tree, unless the
brief says of that path that it "does not exist at base" (a file the card creates), and DONE-WHEN must name the
card's two tests. Exports each BASE through the runner's cache. Exit 1 on
any finding.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_card  # noqa: E402
import toolchains  # noqa: E402


def main(argv: list[str]) -> int:
    findings = 0
    for card in sorted((run_card.ROOT / "cards").glob("*/*.md")):
        if argv and card.parent.name not in argv:
            continue
        meta = run_card.parse_card(card)
        body = card.read_text(encoding="utf-8").split("\n---\n", 1)[1]
        name = f"{card.parent.name}/{card.stem}"
        export = toolchains.bench_cache() / "exports" / f"{meta['language']}-{meta['base_sha']}"
        if not export.is_dir():
            with tempfile.TemporaryDirectory() as td:
                run_card.schema_export(meta["base_sha"], meta["language"], Path(td) / "x")
        paths = re.search(r"^PATHS: (.+)$", body, re.M)
        for rel in (p.strip() for p in paths.group(1).split(",")) if paths else ():
            creates = re.search(re.escape(rel) + r"` does not exist at base", body)
            if not (export / rel).is_file() and not creates:
                print(f"{name}: PATHS names {rel}, which is not a file at BASE")
                findings += 1
        try:
            run_card.gate_tests(meta["done_when"])
        except ValueError as exc:
            print(f"{name}: {exc}")
            findings += 1
    print(f"{findings} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
