#!/usr/bin/env python3
"""The panel: exactly which cards, at which revision, scored by which referee.

  python3 scoring/panel.py write <version>   # regenerate panel.json (bump the version when anything changes)
  python3 scoring/panel.py check             # exit 1 when panel.json no longer matches the tree

panel.json lists every card with its revision, its pinned BASE, the SHA-256
of its brief (the card file's bytes after the front matter: what a solver is
given) and the SHA-256 of its case ledger, plus one digest over the scoring
code. The panel digest is the SHA-256 of all of that in canonical JSON, so
two runs are comparable exactly when they name the same panel digest. Any
change to a brief, a ledger or the scorer changes the digest; a changed
brief or ledger also needs the card's `revision` raised and a CHANGES.md
entry (the check enforces the first, review the second).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "panel.json"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def card_rows() -> list[dict]:
    rows = []
    for path in sorted((ROOT / "cards").glob("*/*.md")):
        text = path.read_bytes()
        front, body = text[4:].split(b"\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in front.decode().splitlines() if ": " in line)
        ledger = ROOT / "scoring" / "cases" / (meta["slot"] + ".jsonl")
        rows.append({"card": f"{path.parent.name}/{path.stem}", "slot": meta["slot"],
                     "base": meta["base"], "revision": int(meta.get("revision", 1)),
                     "brief_sha256": sha(body), "cases_sha256": sha(ledger.read_bytes())})
    return rows


def scoring_digest() -> str:
    """One digest over the scorer: every file that decides a verdict."""
    files = [ROOT / "bench.py", ROOT / "run.sh"]
    files += [p for p in sorted((ROOT / "scoring").rglob("*"))
              if p.is_file() and "__pycache__" not in p.parts and "cases" not in p.relative_to(ROOT).parts[:2]
              and not p.name.startswith("test_")]
    lines = [f"{sha(p.read_bytes())}  {p.relative_to(ROOT).as_posix()}\n" for p in files]
    return sha("".join(lines).encode())


def build(version: str) -> dict:
    body = {"version": version, "scoring_sha256": scoring_digest(), "cards": card_rows()}
    digest = sha(json.dumps(body, sort_keys=True, separators=(",", ":")).encode())
    return {"panel": f"sprint-bench-panel-{version}", "digest": digest, **body}


def load() -> dict:
    return json.loads(PANEL.read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "write":
        panel = build(argv[1])
        if PANEL.is_file():
            old = load()
            if old["version"] != panel["version"] and old["digest"] != panel["digest"]:
                panel["replaces"] = {"panel": old["panel"], "digest": old["digest"]}
            elif "replaces" in old:
                panel["replaces"] = old["replaces"]  # same version rewritten while a change is in review
        PANEL.write_text(json.dumps(panel, indent=1) + "\n", encoding="utf-8")
        print(panel["panel"], panel["digest"])
        return 0
    if argv == ["check"]:
        old = load()
        new = build(old["version"])
        if new["digest"] != old["digest"]:
            was = {c["card"]: c for c in old["cards"]}
            for c in new["cards"]:
                o = was.get(c["card"])
                if o is None:
                    print(f"{c['card']}: not in panel.json")
                elif (c["brief_sha256"], c["cases_sha256"], c["base"]) != (o["brief_sha256"], o["cases_sha256"], o["base"]):
                    print(f"{c['card']}: brief, ledger or BASE changed"
                          + ("" if c["revision"] > o["revision"] else " and its revision was not raised"))
            if new["scoring_sha256"] != old["scoring_sha256"]:
                print("the scoring code changed")
            print("panel.json is stale: raise the version with `python3 scoring/panel.py write <version>`")
            return 1
        print(old["panel"], old["digest"])
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
