#!/usr/bin/env python3
"""Markdown tables of a sweep's standing verdicts, per arm and per language, from perfection/runs/<arm>.tsv.

  summarize.py <runs dir> [<spend.json>]

A row stands unless a later row follows it up: a re-run after a hold, timeout or void replaces it (the replaced hold
is counted in the "re-run holds" column, never as a verdict), and a re-score replaces the verdict of the attempt it
re-scored. A second attempt after a pass or fail stands beside the first and is counted on its own line (attempt 2).
Columns are kept apart: pass, fail (scored: gate or referee red with a named cause), format (a hold of kind
harness-reply: the one-shot harness never reached the scorer, e.g. "reply is not JSON"; never a fail), void (a scorer defect, not a fail), hold, timeout.
"""
import csv, json, sys
from collections import OrderedDict, defaultdict
from pathlib import Path

CATS = ["pass", "fail", "format", "void", "hold", "timeout"]


def category(r):
    v = r["verdict"]
    if v == "fail":
        return "fail" if r["reached_scorer"] == "yes" else "format"  # older rows; tabulate now writes these as holds
    if v == "hold" and r.get("cause", "").startswith("harness-reply"):
        return "format"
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


BEGIN, END = "<!-- results:begin -->", "<!-- results:end -->"


def readme_block(runs_dir: Path, spend=None, stamp=""):
    head = [BEGIN, "", f"## Results ({stamp})" if stamp else "## Results", ""]
    if spend:
        head.append(f"Spend: ${spend['listed']:.2f} at registry prices of the $45 ceiling for all arms together "
                    f"({spend['calls']} calls; proxy refusals at the cap: {spend['refused']}).")
        head.append("")
    head += ["Counts are standing attempts per card (see `tools/summarize.py`): a hold that was re-run is replaced by its",
             "re-run and counted under \"re-run holds\"; a re-score replaces the verdict of the attempt it scored again.",
             "**fail** reached the scorer and was red with a named cause; **format** is the one-shot stock harness's",
             "reply that was not a file map (never scored: it shows nothing about the card); **void** is a red caused",
             "by a scorer defect (F4, csharp2 in the wall), never a fail; a referee case killed at the scorer's own case",
             "time limit is a **timeout**, never a fail. Per-attempt rows: `<arm>.tsv`.", ""]
    return "\n".join(head) + table(runs_dir, spend) + "\n" + END


if __name__ == "__main__":
    args = sys.argv[1:]
    readme = None
    if "--readme" in args:
        k = args.index("--readme"); readme = Path(args[k + 1]); del args[k:k + 2]
    spend = json.load(open(args[1])) if len(args) > 1 else None
    if readme is None:
        print(table(Path(args[0]), spend))
    else:
        import time
        block = readme_block(Path(args[0]), spend, time.strftime("%Y-%m-%d %H:%MZ", time.gmtime()))
        text = readme.read_text()
        if BEGIN in text:
            text = text[:text.index(BEGIN)] + block + text[text.index(END) + len(END):]
        else:
            text = text.rstrip("\n") + "\n\n" + block + "\n"
        readme.write_text(text)
