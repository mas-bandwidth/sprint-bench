#!/usr/bin/env python3
"""The perfection join: one record per card, derived from evidence, then checked.

  python3 perfection/check.py build   # derive every record from the evidence in this tree, write them and PERFECTION.md
  python3 perfection/check.py check   # exit 1 unless every stored record equals what the evidence gives now

A record is never written by hand and never holds a bare yes. Each bar item's
status is computed here from evidence files in this repository, and carries
pointers to them:

  proved            perfection/receipts/<language>/<feature>/{base-red,reference-green,mutant-red}.json,
                    fresh for this card revision on this scorer, all from one reference
  judge_isolation   the four control receipts (good, wrong, missing-silent, duplicate-reply-twice)
  completable       a pass row in perfection/runs/*.tsv on this card's brief
  independent_review  perfection/reviews/verdicts.tsv: one row per reviewer verdict, bound to brief digests
  no_open_defect    no fix or drop verdict on the current revision and no row in perfection/reviews/held.tsv

approved  = stella, johnny and rowan pass on the exact revision + proved.
perfected = approved + judge_isolation + completable + no_open_defect.
A record whose identity (BASE, revision, brief, ledger, pinned ledger digest,
scorer) is not this tree's is stale and counts for nothing.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import prove  # noqa: E402

REQUIRED_REVIEWERS = ("stella", "johnny", "rowan")
REVIEWERS = REQUIRED_REVIEWERS + ("emma",)
PROOF = ("base-red", "reference-green", "mutant-red")
CONTROLS = ("control-good", "control-wrong", "control-missing-silent", "control-duplicate-reply-twice")
IDENTITY = ("revision", "base", "brief_sha256", "cases_sha256", "pinned_cases_sha256", "scoring_sha256")


def tsv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_evidence(root: Path = ROOT) -> dict:
    scoring, rows = prove.current_digests(root)
    here = root / "perfection"
    served = {r["card"]: r for r in tsv(here / "reviews" / "served-briefs.tsv")}
    runs = []
    for path in sorted((here / "runs").glob("*.tsv")):
        for n, r in enumerate(tsv(path), start=2):
            runs.append(dict(r, _pointer=f"perfection/runs/{path.name}:{n}"))
    panel_digest = json.loads((root / "panel.json").read_text(encoding="utf-8")).get("digest", "")
    return {"root": root, "scoring": scoring, "rows": rows, "served": served, "runs": runs,
            "panel": panel_digest, "external": load_external(root),
            "verdicts": tsv(here / "reviews" / "verdicts.tsv"), "held": tsv(here / "reviews" / "held.tsv"),
            "ranks": {r["card"]: r["w24_rank"] for r in tsv(here / "reviews" / "scored.tsv")},
            # the first batch agreed between the reviewers: admit (once proved) or hold, per card
            "selection": {r["card"]: {"batch": 1, "decision": r["decision"], "note": r.get("note", ""),
                                      "proof_source": r.get("proof_source", "")}
                          for r in tsv(here / "reviews" / "selection.tsv")}}


EXTERNAL = "perfection/external/stella-w24"


def load_external(root: Path) -> dict:
    """Stella's published control receipts ({card: [receipt + _pointer]}), one JSON per observed attempt."""
    out = {}
    base = root / EXTERNAL
    for path in sorted(base.rglob("*.json")):
        try:
            r = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("card") and r.get("control"):
            out.setdefault(r["card"], []).append(dict(r, _pointer=path.relative_to(root).as_posix()))
    return out


def card_language(card: str) -> str:
    """The language a card is written in, for every card-name shape in this tree.

    <language>/<stem> (two parts), port/<family>/<language>/<stem> (four parts, the port cards),
    or a bare <stem> (the policy cards, which name no language directory).
    """
    parts = card.split("/")
    if len(parts) == 4 and parts[0] == "port":
        return parts[2]
    return parts[0] if len(parts) > 1 else ""


def card_dir(card: str) -> Path:
    """The card name as a relative path, refusing anything that is not plain path parts."""
    parts = card.split("/")
    if not card or any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"not a card name: {card!r}")
    return Path(*parts)


PIN = "6cd5d4b4b2ab8faa33e2c1b1d29f0ee4528fe267"  # the frozen scorer commit the deployed-route controls name


def deployed_controls(ev: dict, card: str, briefs: set) -> dict:
    """The four controls as run on the deployed worker and private referee (route `w24-deployed`).

    Those receipts name the card as <language>@<slot>, the private panel and the private scorer
    digest; they bind here by BASE, revision, brief, ledger and the public scorer COMMIT they were
    built from. All four must come from one reference and one batch manifest.
    """
    row = ev["rows"][card]
    key = card_language(card) + "@" + row["slot"]
    mine = [r for r in ev.get("external", {}).get(key, [])
            if r.get("route") == "w24-deployed" and r.get("scorer_commit") == PIN
            and r.get("base") == row["base"] and r.get("revision") == row["revision"]
            and r.get("brief_sha256") in briefs
            and r.get("ledger_sha256") in (row["cases_sha256"], row["pinned_cases_sha256"])]
    # the deployed route words its outcomes green / mismatch / hold
    want = {"control-good": ("reference", lambda r: r.get("outcome") in ("pass", "green") and not r.get("reason_kind")),
            "control-wrong": ("wrong", lambda r: r.get("outcome") in ("fail", "mismatch") and r.get("reason_kind") == "mismatch" and bool(r.get("case_ids"))),
            "control-missing-silent": ("missing", lambda r: r.get("outcome") == "hold" and r.get("reason_kind") == "missing-output" and bool(r.get("case_ids"))),
            "control-duplicate-reply-twice": ("duplicate", lambda r: r.get("outcome") == "hold" and r.get("reason_kind") == "duplicate-result" and bool(r.get("case_ids")))}
    best = {}
    for ref in sorted({(r.get("reference_sha256"), r.get("manifest_sha256")) for r in mine if r.get("reference_sha256")}):
        got = {name: next((r for r in mine if r["control"] == control and test(r)
                           and (r.get("reference_sha256"), r.get("manifest_sha256")) == ref), None)
               for name, (control, test) in want.items()}
        if sum(v is not None for v in got.values()) > sum(v is not None for v in best.values()) or not best:
            best = got
    return best or {name: None for name in want}


def fail_kind(cause: str) -> str:
    """Name the kind of a finished red attempt from its recorded cause."""
    c = cause.lower()
    if "mismatch" in c:
        return "mismatch"
    if "malformed" in c:
        return "malformed-reply"
    if "build" in c or "compile" in c:
        return "build-error"
    if "exit" in c:
        return "case-exit"
    return "unnamed"


def external_proof(ev: dict, card: str, briefs: set) -> dict:
    """What the external receipts prove for this card on this exact revision and scorer.

    A receipt counts only when it names this tree's scorer digest, BASE, revision, ledger and
    (public or served) brief: the card's own row, not the whole panel digest, so a fix to another
    card's brief or ledger does not void this card's receipts (coordinator, 2026-12-05). base: not green. reference: pass. wrong: fail with the
    witnessed kind `mismatch` and a named case. missing / duplicate: hold with that cause and a
    named case. reference, wrong, missing and duplicate must name ONE reference digest.
    """
    row = ev["rows"][card]
    mine = [r for r in ev.get("external", {}).get(card, [])
            if r.get("scoring_sha256") == ev["scoring"]
            and r.get("base") == row["base"] and r.get("revision") == row["revision"]
            and r.get("ledger_sha256") in (row["cases_sha256"], row["pinned_cases_sha256"])
            and r.get("brief_sha256") in briefs and r.get("route") == "public-stock-development"]

    def ok(r):
        c = r["control"]
        if c == "base":
            # BASE is not green, for its own reason: the gate fails, and the referee reds (the stub
            # does not build, or answers wrongly) or holds (an interpreted stub raises and prints nothing)
            return (r.get("gate") == "fail" and (
                (r.get("outcome") == "fail" and r.get("referee") == "red" and r.get("reason_kind") in ("build-error", "mismatch"))
                or (r.get("outcome") == "hold" and r.get("referee") == "hold")))
        if c == "reference":
            return r.get("outcome") == "pass" and r.get("gate") == "pass" and r.get("referee") == "green"
        if c == "wrong":
            return r.get("outcome") == "fail" and r.get("reason_kind") == "mismatch" and bool(r.get("case_ids"))
        if c == "missing":
            return r.get("outcome") == "hold" and r.get("reason_kind") == "missing-output" and bool(r.get("case_ids"))
        if c == "duplicate":
            return r.get("outcome") == "hold" and r.get("reason_kind") == "duplicate-result" and bool(r.get("case_ids"))
        return False
    good = [r for r in mine if ok(r)]
    base = next((r for r in good if r["control"] == "base"), None)
    best = {"proved": {}, "controls": {}, "reference_sha256": "", "reference_model": ""}
    for ref in sorted({r.get("reference_sha256") for r in good if r["control"] == "reference" and r.get("reference_sha256")}):
        by = {c: next((r for r in good if r["control"] == c and r.get("reference_sha256") == ref), None)
              for c in ("reference", "wrong", "missing", "duplicate")}
        proved = {"base-red": base, "reference-green": by["reference"], "mutant-red": by["wrong"]}
        controls = {"control-good": by["reference"], "control-wrong": by["wrong"],
                    "control-missing-silent": by["missing"], "control-duplicate-reply-twice": by["duplicate"]}
        score = sum(v is not None for v in proved.values()) + sum(v is not None for v in controls.values())
        if score > sum(v is not None for v in best["proved"].values()) + sum(v is not None for v in best["controls"].values()) or not best["proved"]:
            best = {"proved": proved, "controls": controls, "reference_sha256": ref,
                    "reference_model": (by["reference"] or {}).get("reference_model") or ""}
    return best


def receipts(ev: dict, card: str) -> dict:
    got = {}
    for name in prove.BAR:
        path = ev["root"] / "perfection" / "receipts" / card_dir(card) / (name + ".json")
        r = None
        if path.is_file():
            try:
                r = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                r = None
        if r is not None and not prove.fresh(r, ev["scoring"], ev["rows"][card]):
            r = dict(r, stale=True)
        got[name] = r
    return got


def pointer(card: str, name: str) -> str:
    return f"perfection/receipts/{card_dir(card).as_posix()}/{name}.json"


def derive(ev: dict, card: str) -> dict:
    row = ev["rows"][card]
    served = ev["served"].get(card, {})
    identity = {"revision": row["revision"], "base": row["base"], "brief_sha256": row["brief_sha256"],
                "cases_sha256": row["cases_sha256"], "pinned_cases_sha256": row["pinned_cases_sha256"],
                "scoring_sha256": ev["scoring"]}
    got = receipts(ev, card)
    one = prove.same_reference(got)

    def item(names):
        met = {n: prove.meets(n, got[n]) for n in names}
        evidence = {n: pointer(card, n) for n in names if met[n]}
        missing = [n for n in names if not met[n]]
        return met, evidence, missing

    briefs = {row["brief_sha256"], served.get("served_brief_sha256", "")} - {""}
    chosen = ev.get("selection", {}).get(card) or {}
    ext = external_proof(ev, card, briefs)
    deployed = deployed_controls(ev, card, briefs)

    def from_external(part, names):
        got_ext = {n: ext[part].get(n) for n in names}
        missing = [n for n in names if got_ext[n] is None]
        return {"status": "pass" if not missing else "open", "source": "stella-w24",
                "evidence": {n: r["_pointer"] for n, r in got_ext.items() if r is not None}, "missing": missing}

    met, evidence, missing = item(PROOF)
    own = {"status": "pass" if not missing and one else "open", "source": "prove.py", "evidence": evidence, "missing": missing,
           "one_reference": one,
           "reference_sha256": (got["reference-green"] or {}).get("reference_sha256", "") if met["reference-green"] else "",
           "base_kind": (got["base-red"] or {}).get("base_kind", "") if met["base-red"] else ""}
    theirs = dict(from_external("proved", PROOF), one_reference=True, reference_sha256=ext["reference_sha256"],
                  reference_model=ext["reference_model"])
    met, evidence, missing = item(CONTROLS)
    own_iso = {"status": "pass" if not missing and one else "open", "source": "prove.py", "evidence": evidence, "missing": missing}
    their_iso = from_external("controls", CONTROLS)
    if all(deployed[n] is not None for n in CONTROLS):
        their_iso = {"status": "pass", "source": "stella-w24 deployed route", "missing": [],
                     "evidence": {n: deployed[n]["_pointer"] for n in CONTROLS}}
    # Which proof stands: the agreed selection may require the retained-reference receipts
    # (then this repository's own prove.py receipts are a cross-check only); otherwise either
    # complete set serves, the external one first.
    if chosen.get("proof_source") == "stella-w24":
        proved, isolation = dict(theirs, cross_check=own), dict(their_iso, cross_check=own_iso)
    else:
        proved = theirs if theirs["status"] == "pass" else (own if own["status"] == "pass" else dict(own, other=theirs))
        isolation = their_iso if their_iso["status"] == "pass" else (own_iso if own_iso["status"] == "pass" else dict(own_iso, other=their_iso))

    mine = [r for r in ev["runs"] if r.get("card") == card and r.get("brief_sha256") in briefs]
    solves = [{"model": r.get("model", ""), "harness": r.get("harness", ""), "evidence": r["_pointer"]}
              for r in mine if r.get("verdict") == "pass"]
    # a retained model submission that the frozen scorer passed is a solve on record too
    for part in (ext["proved"].get("reference-green"), deployed.get("control-good")):
        if part and part.get("reference_model") and not any(x["evidence"] == part["_pointer"] for x in solves):
            solves.append({"model": part["reference_model"], "harness": part.get("reference_source") or "",
                           "evidence": part["_pointer"]})
    # Counting (Glenn, 2026-12-05): a fail is an attempt that finished on its own and was red, always with its
    # named kind: mismatch, build-error, case-exit or malformed-reply (all four are fails in model results).
    # Holds (incl. harness-reply: no code graded) and timeouts are never fails. A wrong OUTPUT (mismatch, malformed-reply) twice marks the card
    # suspect. Only a witnessed mismatch is a card-proof witness (the mutant-red item above), never the others.
    fails = [{"kind": fail_kind(r.get("cause") or ""), "evidence": r["_pointer"]} for r in mine if r.get("verdict") == "fail" and r.get("reached_scorer", "yes") != "no"]
    wrong = [f["evidence"] for f in fails if f["kind"] in ("mismatch", "malformed-reply")]
    completable = {"status": "pass" if solves else "open", "solves": solves[:6], "fails": fails[:12],
                   "wrong_answers": wrong, "suspect": len(wrong) >= 2}

    reviewers = {}
    for who in REVIEWERS:
        bound = [v for v in ev["verdicts"] if v.get("card") == card and v.get("reviewer") == who
                 and v.get("bound_brief_sha256") in briefs
                 and v.get("bound_cases_sha256", "") in ("", row["cases_sha256"], row["pinned_cases_sha256"])]
        unbound = [v for v in ev["verdicts"] if v.get("card") == card and v.get("reviewer") == who and v not in bound]
        if bound:
            last = bound[-1]  # verdicts.tsv is in time order: the newest bound verdict stands
            reviewers[who] = {"verdict": last["verdict"], "bound_brief_sha256": last["bound_brief_sha256"],
                              "source": last.get("source", ""), "blockers": last.get("blockers", "")}
        else:
            reviewers[who] = {"verdict": "none", "bound_brief_sha256": "", "source": "",
                              "note": f"{len(unbound)} verdict(s) on other bytes: not counted" if unbound else ""}
    # Rowan's first-pass reviews proved too lenient (they passed revisions an independent reviewer
    # failed). A Rowan pass counts only from the adversarial-v2 standard; an earlier pass is shown,
    # not counted, until the card is read again.
    rowan_pending = reviewers["rowan"]["verdict"] == "pass" and "[adversarial-v2]" not in reviewers["rowan"]["source"]
    if rowan_pending:
        reviewers["rowan"] = dict(reviewers["rowan"], verdict="pass-pending-rereview")
    passed = [w for w in REQUIRED_REVIEWERS if reviewers[w]["verdict"] == "pass" and reviewers[w]["source"]]
    review = {"status": "pass" if len(passed) == len(REQUIRED_REVIEWERS) else
              ("fail" if any(reviewers[w]["verdict"] in ("fix", "drop") for w in REVIEWERS) else "open"),
              "reviewers": reviewers}

    defects = [{"source": f"{w} review", "state": "open", "note": reviewers[w].get("blockers", "") or reviewers[w]["verdict"]}
               for w in REVIEWERS if reviewers[w]["verdict"] in ("fix", "drop")]
    defects += [{"source": h.get("source", ""), "state": "open", "note": h.get("note", "")}
                for h in ev["held"] if h.get("card") == card or (h.get("card", "").endswith("/*") and card.startswith(h["card"][:-1]))]
    if completable["suspect"]:
        defects.append({"source": "run history", "state": "suspect",
                        "note": "two or more attempts finished with a wrong answer: check for a flaw"})
    no_defect = {"status": "open" if defects else "pass", "defects": defects,
                 "evidence": [] if defects else ["perfection/reviews/verdicts.tsv", "perfection/reviews/held.tsv"]}

    held = (ev.get("selection", {}).get(card) or {}).get("decision") == "hold"
    blocked = [d for d in defects if d["state"] == "open" and not d["source"].endswith(" review")]
    relayed = [w for w in REQUIRED_REVIEWERS if "relayed" in reviewers[w].get("source", "")]
    others_pass = all(reviewers[w]["verdict"] == "pass" for w in REQUIRED_REVIEWERS if w != "rowan")
    flags = ((["approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted"]
              if rowan_pending and others_pass and proved["status"] == "pass" else []) +
             [f"{w}'s pass is relayed, not yet in that reviewer's own record" for w in relayed] +
             (["approved on its reviews and proof, pending an open defect: " + blocked[0]["note"][:120]]
              if blocked and review["status"] == "pass" and proved["status"] == "pass" else []))
    approved = review["status"] == "pass" and proved["status"] == "pass" and not held and not blocked
    perfected = approved and isolation["status"] == "pass" and completable["status"] == "pass" and no_defect["status"] == "pass"
    rank = ev["ranks"].get(card, "")
    return {"card": card, **identity, "served_brief_sha256": served.get("served_brief_sha256", ""),
            "scored_rank": int(rank) if rank else None, "selection": ev.get("selection", {}).get(card),
            "bar": {"proved": proved, "judge_isolation": isolation, "completable": completable,
                    "independent_review": review, "no_open_defect": no_defect},
            "flags": flags, "approved": approved, "perfected": perfected}


def problems(record: dict, ev: dict) -> list[str]:
    """Everything wrong with a stored record: stale identity, a pass without evidence, drift from the evidence."""
    card = record.get("card", "?")
    if card not in ev["rows"]:
        return [f"{card}: no such card in this tree"]
    out = []
    fresh = derive(ev, card)
    for key in IDENTITY:
        if record.get(key) != fresh[key]:
            out.append(f"{card}: stale: {key} is {record.get(key)!r}, this tree gives {fresh[key]!r}; the record counts for nothing")
    bar = record.get("bar", {})
    for name in ("proved", "judge_isolation"):
        item = bar.get(name, {})
        if item.get("status") == "pass" and (not item.get("evidence") or item.get("missing")):
            out.append(f"{card}: {name} says pass without a receipt for every part")
        for path in (item.get("evidence") or {}).values():
            if not (ev["root"] / path).is_file():
                out.append(f"{card}: {name} points at {path}, which is not in the tree")
    if bar.get("completable", {}).get("status") == "pass" and not bar["completable"].get("solves"):
        out.append(f"{card}: completable says pass without a recorded solve")
    review = bar.get("independent_review", {})
    if review.get("status") == "pass":
        for who in REQUIRED_REVIEWERS:
            r = review.get("reviewers", {}).get(who, {})
            if r.get("verdict") != "pass" or not r.get("source") or not r.get("bound_brief_sha256"):
                out.append(f"{card}: independent_review says pass without a bound, sourced pass from {who}")
    if bar.get("no_open_defect", {}).get("status") == "pass" and bar["no_open_defect"].get("defects"):
        out.append(f"{card}: no_open_defect says pass and lists a defect")
    if not out and record != fresh:
        differs = [k for k in fresh if record.get(k) != fresh[k]]
        out.append(f"{card}: the stored record is not what the evidence gives now (differs in {', '.join(differs)}); run build")
    return out


def record_path(root: Path, card: str) -> Path:
    path = card_dir(card)
    return root / "perfection" / "records" / path.parent / (path.name + ".json")


def page(records: list[dict]) -> str:
    def mark(item):
        return {"pass": "pass", "fail": "FAIL", "open": "open"}[item["status"]]
    approved = [r for r in records if r["approved"]]
    perfected = [r for r in records if r["perfected"]]
    three = [r for r in records if r["bar"]["independent_review"]["status"] == "pass"]
    lines = ["# Perfection", "",
             "Written by `python3 perfection/check.py build` from the evidence in this repository; "
             "`check` fails when a record and its evidence disagree. The bar is in `perfection/README.md`.", "",
             f"- cards considered: {len(records)}",
             f"- **perfected: {len(perfected)}**",
             f"- **approved (three reviews on the exact revision + development proof): {len(approved)}**",
             f"- three passing reviews, proof pending: {len([r for r in three if not r['approved']])}",
             f"- batch 1 (agreed selection): {sum(1 for r in records if (r.get('selection') or {}).get('decision') == 'admit')} to admit once proved, "
             f"{sum(1 for r in records if (r.get('selection') or {}).get('decision') == 'admit' and r['approved'])} approved so far; "
             f"{sum(1 for r in records if (r.get('selection') or {}).get('decision') == 'hold')} held", "",
             "| card | rank | rev | proved | isolation | completable | stella | johnny | rowan | emma | defects | approved | perfected |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    order = sorted(records, key=lambda r: (not r["perfected"], not r["approved"],
                                           r["bar"]["independent_review"]["status"] != "pass", r["card"]))
    for r in order:
        bar = r["bar"]
        rv = bar["independent_review"]["reviewers"]
        lines.append("| " + " | ".join([
            r["card"] + (f" [batch 1: {r['selection']['decision']}]" if r.get("selection") else ""),
            str(r["scored_rank"] or ""), str(r["revision"]), mark(bar["proved"]), mark(bar["judge_isolation"]),
            mark(bar["completable"]) + (" (suspect)" if bar["completable"]["suspect"] else ""),
            *(rv[w]["verdict"] for w in REVIEWERS), str(len(bar["no_open_defect"]["defects"]) or ""),
            ("yes" if r["approved"] else "") + ("; ".join([""] + r.get("flags", [])) if r.get("flags") else ""),
            "yes" if r["perfected"] else ""]) + " |")
    return "\n".join(lines) + "\n"


def build(root: Path = ROOT) -> list[dict]:
    ev = load_evidence(root)
    records = [derive(ev, card) for card in sorted(ev["rows"])]
    for r in records:
        path = record_path(root, r["card"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
    (root / "perfection" / "PERFECTION.md").write_text(page(records), encoding="utf-8")
    return records


def check(root: Path = ROOT) -> list[str]:
    ev = load_evidence(root)
    out = []
    for card in sorted(ev["rows"]):
        path = record_path(root, card)
        if not path.is_file():
            out.append(f"{card}: no record")
            continue
        out += problems(json.loads(path.read_text(encoding="utf-8")), ev)
    return out


def main(argv: list[str]) -> int:
    if argv == ["build"]:
        records = build()
        print(f"cards {len(records)}; approved {sum(r['approved'] for r in records)}; "
              f"perfected {sum(r['perfected'] for r in records)}")
        return 0
    if argv == ["check"]:
        found = check()
        print("\n".join(found[:40]) or "every record matches its evidence")
        return 1 if found else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
