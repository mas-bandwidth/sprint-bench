#!/usr/bin/env python3
"""Markdown tables of a sweep's standing verdicts, per arm and per language, from perfection/runs/<arm>.tsv.

  summarize.py <runs dir> [<spend.json>]

A row stands unless a later row follows it up: a re-run after a hold, timeout or void replaces it (the replaced hold
is counted in the "re-run holds" column, never as a verdict), and a re-score replaces the verdict of the attempt it
re-scored. A second attempt after a pass or fail stands beside the first and is counted on its own line (attempt 2).
Columns are kept apart: pass, fail (scored: gate or referee red with a named cause), format (a fail of the one-shot
harness that never reached the scorer, e.g. "reply is not JSON"), void (a scorer defect, not a fail), hold, timeout.
"""
import csv, json, sys
from collections import OrderedDict, defaultdict
from pathlib import Path

CATS = ["pass", "fail", "format", "void", "hold", "timeout"]


def category(r):
    v = r["verdict"]
    if v == "fail":
        return "fail" if r["reached_scorer"] == "yes" else "format"
    if v.startswith("void"):
        return "void"
    return v if v in CATS else "hold"


def standing(rows):
    replaced = set()
    rescored = {}
    for r in rows:
        if r["kind"].startswith("re-run after"):
            replaced.add(r["re_run_of"])
        elif r["kind"] == "re-score":
            rescored[r["re_run_of"]] = r
    out, rerun_holds = [], []
    for r in rows:
        if r["kind"] == "re-score":
            continue
        if r["attempt_id"] in replaced:
            rerun_holds.append(r); continue
        out.append(rescored.get(r["attempt_id"], r))
    return out, rerun_holds


def table(runs_dir: Path, spend=None):
    lines = []
    for tsv in sorted(runs_dir.glob("*.tsv")):
        arm = tsv.stem
        rows = list(csv.DictReader(tsv.open(), delimiter="\t"))
        st, rh = standing(rows)
        by = defaultdict(lambda: OrderedDict((c, 0) for c in CATS + ["re-run holds"]))
        for r in st:
            key = (r["card"].split("/")[0], int(r["attempt"]))
            by[key][category(r)] += 1
        for r in rh:
            by[(r["card"].split("/")[0], int(r["attempt"]))]["re-run holds"] += 1
        tot = defaultdict(lambda: OrderedDict((c, 0) for c in CATS + ["re-run holds"]))
        for (lang, att), c in by.items():
            for k, v in c.items():
                tot[att][k] += v
        cost = ""
        if spend and arm in spend.get("arms", {}):
            cost = f", spend ${spend['arms'][arm]['listed']:.2f}"
        lines.append(f"### {arm}{cost}\n")
        lines.append("| language | attempt | " + " | ".join(CATS + ["re-run holds"]) + " |")
        lines.append("|---|---|" + "---|" * (len(CATS) + 1))
        for (lang, att) in sorted(by):
            lines.append(f"| {lang} | {att} | " + " | ".join(str(v) for v in by[(lang, att)].values()) + " |")
        for att in sorted(tot):
            lines.append(f"| **all** | {att} | " + " | ".join(f"**{v}**" for v in tot[att].values()) + " |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    spend = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
    print(table(Path(sys.argv[1]), spend))
