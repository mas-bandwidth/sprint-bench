#!/usr/bin/env python3
"""Turn a bench's sweep results into per-attempt TSV rows (run on the bench; stdout is TSV without a header).

  tabulate.py <arm> <host-label> <model> <harness> <results.jsonl>... [--rescore <rescore.jsonl>]

Each results file is a bench.py --out <name>.json.jsonl, given in the order the runs were made; every entry is one
attempt. --rescore names a file of re-scores (one JSON line each, with arm, card, the scorer's verdict line and the
scoring_sha256 of the scorer that made it): a re-score is the same attempt scored again, never a new attempt.

Columns (COLUMNS): attempt_id is "<host label>/<run>:<line>"; kind is first, re-run after hold|timeout|void (the earlier entry made
no scored verdict, so it is the same attempt number), second attempt (after a pass or fail: attempt + 1, recorded beside
the first) or re-score; re_run_of is the attempt_id the row follows up. reached_scorer is yes when a submission was
scored (gate and referee ran); an attempt with reached_scorer=no graded no code, so it is a HOLD with cause
"harness-reply: ..." (e.g. the stock harness's "reply is not JSON"), never a fail. A fail that a known scorer defect caused is recorded as
verdict void-by-scorer-defect (VOID_RULES), never as a fail; a "fail" whose referee case was killed at the scorer's own
case time limit is recorded as a timeout (referee_case_timeout). kept_tree_sha256 is a digest over the card's PATHS
files in ~/perfect-100/keep/<arm>/<language>_<slot>: sha256 of the lines "<sha256 of the file>  <path>\\n", paths
sorted, "MISSING" for a file the tree lacks; empty when nothing was kept; "superseded" for an attempt whose tree a
later attempt of the card overwrote (bench.py keeps only the latest).
"""
import hashlib, json, re, sys
from pathlib import Path

COLUMNS = ["card", "revision", "brief_sha256", "cases_sha256", "scoring_sha256", "attempt_id", "attempt", "kind",
           "re_run_of", "model", "harness", "host", "verdict", "cause", "reached_scorer", "gate", "referee", "seconds",
           "kept_tree_sha256"]


def f4_dotnet_hang(arm, r):
    """Scorer finding F4: in the candidate wall dotnet hangs without /etc/passwd; the card's gate kills the build
    after its own limit and reports both tests as FAIL. Every csharp2 gate red of that shape is the scorer's."""
    out = r.get("gate_output", "") or ""
    return (r["card"].startswith("csharp2/") and r.get("verdict") == "fail" and "dotnet" in out
            and "signal: killed" in out)


VOID_RULES = [("F4", "dotnet hangs in the scorer's wall without /etc/passwd (perfection/receipts/SCORER-FINDINGS.md F4)",
               f4_dotnet_hang)]


def referee_case_timeout(r):
    """The referee killed a case at its own time limit and the scorer called it red. A case that did not finish on
    its own is a timeout, never a fail (the sweep's locked rule), whatever the scorer printed."""
    return r.get("verdict") == "fail" and "exit=timeout" in str(r.get("cause") or "")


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


def rows(arm, host, model, harness, files, root: Path, keep: Path, rescore_file=None):
    panel_doc = json.load(open(root / "panel.json"))
    panel = {c["card"]: c for c in panel_doc["cards"]}
    entries = []  # (run, line number, entry, is_rescore)
    for f in files:
        if not Path(f).is_file():
            continue  # a run listed in the order file that has no result yet
        run = Path(f).name.removesuffix(".json.jsonl")
        for n, line in enumerate(open(f, encoding="utf-8"), 1):
            if line.strip():
                e = json.loads(line)
                if "deferred: this card's attempt runs in" in str(e.get("cause") or ""):
                    continue  # handed to another run before any model call: not an attempt
                entries.append((run, n, e, False))
    if rescore_file and Path(rescore_file).is_file():
        for n, line in enumerate(open(rescore_file, encoding="utf-8"), 1):
            if line.strip():
                r = json.loads(line)
                if r.get("arm") == arm:
                    entries.append(("rescore", n, r, True))
    last_tree = {}
    for i, (_, _, r, resc) in enumerate(entries):
        if not resc and str(r.get("submission", "")).startswith("made"):
            last_tree[r["card"]] = i
    prev = {}  # card -> (attempt_id, attempt number, verdict)
    out = []
    for i, (run, n, r, resc) in enumerate(entries):
        card = r["card"]
        p = panel.get(card, {})
        verdict, cause = r.get("verdict", "hold"), clean(r.get("cause"))
        for name, why, rule in VOID_RULES:
            if rule(arm, r):
                verdict, cause = "void-by-scorer-defect", clean(f"scorer finding {name}: {why}; the scorer said: {cause}")
        if verdict == "fail" and referee_case_timeout(r):
            verdict, cause = "timeout", clean(f"a referee case hit the scorer's own time limit (not finished, so not a fail); the scorer said: {cause}")
        aid = f"{host.replace(' ', '-')}/{run}:{n}"
        before = prev.get(card)
        if resc:
            kind, rerun_of, attempt = "re-score", before[0] if before else "", before[1] if before else 1
            reached = "yes"
        else:
            if before is None:
                kind, rerun_of, attempt = "first", "", 1
            elif before[2] in ("pass", "fail"):
                kind, rerun_of, attempt = "second attempt" if before[1] == 1 else "further attempt", before[0], before[1] + 1
            else:
                kind = "re-run after " + ("void" if before[2].startswith("void") else before[2])
                rerun_of, attempt = before[0], before[1]
            reached = "yes" if str(r.get("submission", "")).startswith("made") else "no"
            if verdict == "fail" and reached == "no":
                # no code was graded, so nothing finished red: a harness or format incident, a hold, never a fail
                verdict, cause = "hold", clean(f"harness-reply: {cause}")
        lang = card.split("/")[0]
        tree = keep / f"{lang}_{r['slot']}"
        if resc:
            kept = tree_digest(tree, paths_of(root / "cards" / f"{card}.md")) if tree.is_dir() else "absent"
        elif reached == "no":
            kept = ""
        elif last_tree.get(card) != i:
            kept = "superseded"
        elif tree.is_dir():
            kept = tree_digest(tree, paths_of(root / "cards" / f"{card}.md"))
        else:
            kept = "absent"
        scoring = r.get("scoring_sha256") if resc else panel_doc.get("scoring_sha256", "")
        out.append([card, str(r.get("revision", "")), p.get("brief_sha256", ""), p.get("cases_sha256", ""),
                    scoring or "", aid, str(attempt), kind, rerun_of, model, harness, host, verdict, cause, reached,
                    clean(r.get("gate")), clean(r.get("referee")), str(r.get("seconds", "")), kept])
        if resc:
            prev[card] = (before[0] if before else aid, attempt, verdict)
        else:
            prev[card] = (aid, attempt, verdict)
    return out


def main(argv):
    args = argv[1:]
    rescore = None
    if "--rescore" in args:
        k = args.index("--rescore"); rescore = args[k + 1]; del args[k:k + 2]
    if len(args) < 5:
        print(__doc__, file=sys.stderr); return 2
    arm, host, model, harness, *files = args
    home = Path.home() / "perfect-100"
    for row in rows(arm, host, model, harness, files, home / "sprint-bench", home / "keep" / arm, rescore):
        print("\t".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
