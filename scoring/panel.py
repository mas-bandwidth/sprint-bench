#!/usr/bin/env python3
"""The panel: exactly which cards, at which revision, scored by which referee.

  python3 scoring/panel.py write <version>   # regenerate panel.json (bump the version when anything changes)
  python3 scoring/panel.py check             # exit 1 when panel.json no longer matches the tree

panel.json lists every card with its revision, its pinned BASE, the SHA-256
of its brief (the card file's bytes after the front matter: what a solver is
given), the SHA-256 of the case ledger it is graded on (its language's own
ledger in the tree, else the ledger its front matter declares, else the
shared ledger) and the ledger digest the card's front matter requires
(`cases_sha256:`, "" when none), plus one digest over the scoring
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
sys.path.insert(0, str(ROOT / "scoring" / "tools"))
from case_ledger import selected_sha256


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def card_rows() -> list[dict]:
    rows = []
    for path in sorted((ROOT / "cards").glob("*/*.md")):
        text = path.read_bytes()
        front, body = text[4:].split(b"\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in front.decode().splitlines() if ": " in line)
        declared = meta.get("cases_sha256", "").strip()
        rows.append({"card": f"{path.parent.name}/{path.stem}", "slot": meta["slot"],
                     "base": meta["base"], "revision": int(meta.get("revision", 1)),
                     "brief_sha256": sha(body),
                     # the ledger the card is graded on: its own file in the tree, else the
                     # ledger it declares (a private one), else the shared public ledger
                     "cases_sha256": selected_sha256(ROOT / "scoring", path.parent.name, meta["slot"], declared),
                     # the ledger digest the card itself requires (front matter), "" when it
                     # declares none: the pin decides whether the card is graded at all, so it
                     # is part of the card's identity and of the panel digest
                     "pinned_cases_sha256": declared})
    for path in sorted((ROOT / "cards" / "port").glob("*/*/*.md")):
        front, body = path.read_bytes()[4:].split(b"\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in front.decode().splitlines() if ": " in line)
        card = path.relative_to(ROOT / "cards").with_suffix("").as_posix()
        rows.append({"card": card, "slot": meta["slot"], "base": meta["base"],
                     "revision": int(meta["revision"]), "brief_sha256": sha(body),
                     "cases_sha256": meta["cases_sha256"], "pinned_cases_sha256": meta["cases_sha256"],
                     "base_files_sha256": meta["base_files_sha256"], "owned": meta["owned"]})
    for path in sorted((ROOT/"cards").glob("*.md")):
        front,body=path.read_bytes()[4:].split(b"\n---\n",1)
        meta=dict(line.split(": ",1) for line in front.decode().splitlines() if ": " in line)
        if meta.get("family") != "policy":
            continue
        rows.append(dict(card=path.stem,slot=meta["slot"],base=meta["base"],revision=int(meta["revision"]),
                         brief_sha256=sha(body),cases_sha256=meta["cases_sha256"],pinned_cases_sha256=meta["cases_sha256"],
                         bundle_sha256=meta["bundle_sha256"],owned=meta["owned"],family="policy"))
    return sorted(rows, key=lambda row: row["card"])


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


def load(path: Path | None = None) -> dict:
    return json.loads((path or PANEL).read_text(encoding="utf-8"))


def verify(path: Path | None = None) -> str:
    """"" when panel.json is exactly the panel of this tree, else the first difference.

    The stored file is compared field by field and row by row with a fresh
    build: a stored row that was edited is caught even when the stored
    digest was left alone.
    """
    try:
        stored = load(path)
    except (OSError, ValueError) as exc:
        return f"panel.json cannot be read ({exc})"
    if not isinstance(stored, dict) or not isinstance(stored.get("version"), str):
        return "panel.json has no version"
    fresh = build(stored["version"])
    extra = set(stored) - set(fresh) - {"replaces"}
    if extra:
        return "panel.json has unknown fields: " + ", ".join(sorted(extra))
    for key in ("panel", "version", "scoring_sha256"):
        if stored.get(key) != fresh[key]:
            return f"{key} is {stored.get(key)!r}; this tree gives {fresh[key]!r}"
    rows = stored.get("cards")
    if not isinstance(rows, list):
        return "panel.json has no card rows"
    was = {r.get("card"): r for r in rows if isinstance(r, dict)}
    for row in fresh["cards"]:
        old = was.get(row["card"])
        if old is None:
            return f"{row['card']} is not in panel.json"
        for field, value in row.items():
            if old.get(field) != value:
                note = ""
                if field in ("brief_sha256", "cases_sha256", "base") and old.get("revision") == row["revision"]:
                    note = " (and its revision was not raised)"
                return f"{row['card']}: {field} is {old.get(field)!r}; this tree gives {value!r}{note}"
        if set(old) != set(row):
            return f"{row['card']}: unknown fields in its row"
    if rows != fresh["cards"]:
        return "panel.json lists cards this tree does not have, lists one twice, or is out of order"
    body = {"version": stored["version"], "scoring_sha256": stored["scoring_sha256"], "cards": rows}
    recomputed = sha(json.dumps(body, sort_keys=True, separators=(",", ":")).encode())
    if stored.get("digest") != recomputed:
        return f"digest is {stored.get('digest')!r}; the stored rows give {recomputed!r}"
    if stored.get("digest") != fresh["digest"]:
        return f"digest is {stored.get('digest')!r}; this tree gives {fresh['digest']!r}"
    return ""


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
        problem = verify()
        if problem:
            print(problem)
            print("panel.json is stale: raise the version with `python3 scoring/panel.py write <version>`")
            return 1
        stored = load()
        print(stored["panel"], stored["digest"])
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
