#!/usr/bin/env python3
"""Turn a bench host's sweep results into per-attempt TSV rows (run on the bench, stdout is TSV without a header).

  tabulate.py <arm> <host> <model> <harness> <results.jsonl>...

Each jsonl is a bench.py --out <name>.json.jsonl, in the order the runs were made; every entry is one attempt. The
attempt number counts the card's earlier attempts in this arm whose verdict was a pass or a fail (a re-run after a
hold or a timeout is not a second attempt; a re-run after a fail is). kept_tree_sha256 is a digest over the card's
PATHS files in ~/perfect-100/keep/<arm>/<language>_<slot>: sha256 of the lines "<sha256 of the file>  <path>\\n",
paths in sorted order, "MISSING" for a file the tree lacks; empty when no tree was kept (no submission). Only the
latest attempt of a card has a kept tree (bench.py overwrites it), so earlier attempts get "superseded".
"""
import hashlib, json, os, re, sys
from pathlib import Path

COLUMNS = ["card", "revision", "brief_sha256", "attempt", "run", "model", "harness", "host", "verdict", "cause",
           "gate", "referee", "seconds", "kept_tree_sha256"]


def paths_of(card_md: Path) -> list:
    m = re.search(r"^PATHS: (.+)$", card_md.read_text(encoding="utf-8"), re.M)
    return sorted(p.strip() for p in m.group(1).split(",")) if m else []


def tree_digest(tree: Path, paths: list) -> str:
    lines = []
    for p in paths:
        f = tree / p
        h = hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() and not f.is_symlink() else "MISSING"
        lines.append(f"{h}  {p}\n")
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def clean(text) -> str:
    return re.sub(r"[\t\r\n]+", " ", str(text if text is not None else ""))[:300]


def rows(arm, host, model, harness, files, root: Path, keep: Path):
    panel = {c["card"]: c for c in json.load(open(root / "panel.json"))["cards"]}
    entries = []
    for f in files:
        for line in open(f, encoding="utf-8"):
            if line.strip():
                entries.append((Path(f).name.removesuffix(".json.jsonl"), json.loads(line)))
    last = {}
    for i, (_, r) in enumerate(entries):
        last[r["card"]] = i
    counted = {}
    out = []
    for i, (run, r) in enumerate(entries):
        card = r["card"]
        if r["verdict"] in ("pass", "fail"):
            counted[card] = counted.get(card, 0) + 1
            attempt = str(counted[card])
        else:
            attempt = str(counted.get(card, 0) + 1)
        lang = card.split("/")[0]
        tree = keep / f"{lang}_{r['slot']}"
        if not r.get("submission", "").startswith("made"):
            kept = ""
        elif last[card] != i:
            kept = "superseded"
        elif tree.is_dir():
            kept = tree_digest(tree, paths_of(root / "cards" / f"{card}.md"))
        else:
            kept = "absent"
        p = panel.get(card, {})
        out.append([card, str(r.get("revision", "")), p.get("brief_sha256", ""), attempt, run, model, harness, host,
                    r["verdict"], clean(r.get("cause")), clean(r.get("gate")), clean(r.get("referee")),
                    str(r.get("seconds", "")), kept])
    return out


def main(argv):
    if len(argv) < 6:
        print(__doc__, file=sys.stderr); return 2
    arm, host, model, harness, *files = argv[1:]
    home = Path.home() / "perfect-100"
    for row in rows(arm, host, model, harness, files, home / "sprint-bench", home / "keep" / arm):
        print("\t".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
