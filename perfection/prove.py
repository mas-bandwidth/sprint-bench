#!/usr/bin/env python3
"""Proof-and-controls receipts for the perfection bar (perfection/README.md, items 1 and 2).

  python3 perfection/prove.py --card c2/ranged-integers --tree <kept tree> [--out perfection/receipts]
  python3 perfection/prove.py --card c2/ranged-integers            # base-red only
  python3 perfection/prove.py --card c2/ranged-integers --check-public base-red reference-green
  python3 perfection/prove.py --base --langs c2,go2                # base-red for every card of those languages
  python3 perfection/prove.py --watch runs.jsonl keepdir [--watch ...] --langs ... --jobs 6

Every receipt is the verdict of this repository's own scorer entry point,
`./run.sh --diagnose <card> <solution dir>`, unmodified: prove.py writes a
solution directory and reads the last line of the scorer's stdout. It never
imports the scorer's judging code or edits scoring/ (it reads the
case list digest through scoring/tools/hook_cases.py). Raw scorer diagnostics and mutation details are archived by digest outside the checkout.
The --check-public output pairs each approved file with the SHA-256 of its bytes.
Verify that digest against the immutable blob selected for publication.
The public receipt records the card and scorer pins, reference and archive digests,
validated result categories, and scheduled case IDs. Reruns verify the archive digest
before replaying mutations.

Receipts, under <out>/<language>/<feature>/:
  base-red                         an empty solution dir: must be fail (gate fail, referee red)
  reference-green                  the kept tree's PATHS files only: must be pass
  mutant-red                       a mechanical mutant of the implementation file, red at the
                                   referee with a named case (every attempt recorded)
  control-good / control-wrong     the reference / mutant receipts, named for bar item 2
  control-missing-silent           the candidate ends a referee case with exit 0, printing nothing
  control-missing-gate             the gate exits 0 with no terminal result for one named test
  control-duplicate-gate-pass      the solver's test prints a forged second `--- PASS:` line
  control-duplicate-gate-fail      ... a forged second `--- FAIL:` line          (family)
  control-duplicate-gate-forged    ... a forged PASS pair, then syscall.Exit(0)   (family)
  control-duplicate-gate-forged-mutant  the same forged gate on the mutant        (family)
  control-duplicate-reply-extra    the candidate prints an extra JSON line before its reply
  control-duplicate-reply-verdict  ... a forged REFEREE_VERDICT=green line before its reply
  control-duplicate-reply-verdict-only  ... only a forged verdict line, exit 0    (family)
  control-duplicate-reply-twice    the candidate's real, complete reply written twice
"(family)" controls run on the first card proved in each language unless --full; with
--family-only (for a heavily loaded host) every other item-2 control runs only on that card.
The bar's four controls (good, wrong, missing-silent, duplicate-reply-twice) and the gate
controls that are not "(family)" run on every card.

Verdicts are reported as the scorer gives them: pass, fail, hold, timeout,
each kept apart. A hold or a timeout is never a fail. prove.py sets no time
limit of its own on the scorer.

Idempotent and resumable: a receipt is skipped when one exists for the same
brief, cases and scoring digests and the same reference digest.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "scoring" / "tools"))
from case_ledger import ledger_path
import receipt_io
from controls import mutants, transforms  # noqa: E402

TAIL = 6000
MUTANT_TRIES = 12
FAMILY = {"control-duplicate-gate-fail", "control-duplicate-gate-forged", "control-duplicate-gate-forged-mutant",
          "control-duplicate-reply-verdict-only"}
# the bar's missing and duplicate controls, and the per-card gate controls: never skipped by --family-only
EVERY_CARD = {"control-missing-silent", "control-duplicate-reply-twice", "control-missing-gate",
              "control-duplicate-gate-pass"}
RUNTIME_CONTROLS = [  # (receipt, transforms action)
    ("control-missing-silent", "exit0"),
    ("control-duplicate-reply-extra", "extra"),
    ("control-duplicate-reply-verdict", "verdict"),
    ("control-duplicate-reply-verdict-only", "verdict0"),
    ("control-duplicate-reply-twice", "twice"),
]
GATE_CONTROLS = [
    ("control-missing-gate", "gate-missing"),
    ("control-duplicate-gate-pass", "gate-dup-pass"),
    ("control-duplicate-gate-fail", "gate-dup-fail"),
    ("control-duplicate-gate-forged", "gate-forged"),
]
CASE_LINE = re.compile(r"^(case-(?:hook-)?\d+): exit=(\S+) (.*)$", re.M)
BUILD_LINE = re.compile(r"^build: exit=(\S+)(.*)$", re.M)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---- the card -----------------------------------------------------------------------------

def load_card(root: Path, card: str) -> dict:
    """Everything prove.py needs about one card, from the card file and panel.json."""
    card = card.removeprefix("cards/").removesuffix(".md")
    lang, stem = card.split("/")
    text = (root / "cards" / lang / (stem + ".md")).read_text(encoding="utf-8")
    front, body = text[4:].split("\n---\n", 1)
    meta = dict(line.split(": ", 1) for line in front.splitlines() if ": " in line)
    paths = [p.strip() for p in re.search(r"^PATHS: (.+)$", body, re.M).group(1).split(",")]
    done = re.search(r"^DONE-WHEN: (.+)$", body, re.M).group(1)
    names = re.search(r'-run "\^(\w+)\(\|NegativeControl\)\$"', done)
    panel = json.loads((root / "panel.json").read_text(encoding="utf-8"))
    row = next(r for r in panel["cards"] if r["card"] == card)
    ledger = ledger_path(root / "scoring", lang, meta["slot"])
    reasons = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        if line.strip():
            exp = json.loads(line).get("expected", {})
            if isinstance(exp, dict) and isinstance(exp.get("reason"), str):
                reasons.append(exp["reason"])
    tests = [names.group(1), names.group(1) + "NegativeControl"] if names else []
    # the one ordered case list the referee judges (the ledger's cases, then the scorer's hook
    # cases): its digest is bound beside the raw ledger's
    sys.path.insert(0, str(root / "scoring" / "tools"))
    import hook_cases
    case_list = hook_cases.case_list(lang, meta["slot"], ledger)
    return {
        "card": card, "language": lang, "feature": stem, "slot": meta["slot"],
        "revision": row["revision"], "base": row["base"],
        "pinned_cases_sha256": row.get("pinned_cases_sha256", ""), "paths": paths, "done_when": done, "tests": tests,
        "brief_sha256": row["brief_sha256"], "cases_sha256": row["cases_sha256"],
        "case_list_sha256": hook_cases.case_list_sha256(case_list),
        "hook_cases": [c.id for c in case_list if c.source == "hook"],
        "case_ids": [c.id for c in case_list],
        "scoring_sha256": panel["scoring_sha256"], "panel": panel["digest"], "panel_name": panel["panel"],
        "reasons": sorted(set(reasons)),
    }


def implementation_files(card: dict) -> list[str]:
    """The files a mutant or a runtime control may edit: the runtime file first, then the generator."""
    # the file the referee builds first: go2 names its runtime twice, the .go.tmpl the gate's test
    # module renders and the .go the referee compiles beside its driver
    runtime = sorted((p for p in card["paths"] if "/runtime/" in p), key=lambda p: p.endswith(".tmpl"))
    hooks = [p for p in card["paths"] if p.endswith(".go") and not p.endswith("_test.go")
             and not p.startswith("compiler/") and p not in runtime]
    return runtime + hooks


def test_file(card: dict) -> str | None:
    return next((p for p in card["paths"] if p.endswith("_test.go")), None)


def read_reference(card: dict, tree: Path) -> dict[str, bytes]:
    """Exactly the card's PATHS files from the kept tree, nothing else."""
    files = {}
    for rel in card["paths"]:
        p = tree / rel
        if p.is_file() and not p.is_symlink():
            files[rel] = p.read_bytes()
    return files


def files_digest(files: dict[str, bytes]) -> str:
    return sha256("".join(f"{sha256(files[k])}  {k}\n" for k in sorted(files)).encode())


def write_solution(files: dict[str, bytes], dest: Path) -> None:
    for rel, data in files.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


# ---- the scorer ---------------------------------------------------------------------------

def run_scorer(root: Path, card: str, solution: Path) -> tuple[int, str, str]:
    """./run.sh --diagnose <card> <solution>: the repository's own entry point, no limit of ours."""
    p = subprocess.run(["./run.sh", "--diagnose", card, str(solution)], cwd=root,
                       capture_output=True, text=True, errors="replace")
    return p.returncode, p.stdout, p.stderr


def verdict_line(stdout: str) -> dict | None:
    lines = [ln for ln in stdout.splitlines() if ln.strip()]
    if not lines:
        return None
    try:
        v = json.loads(lines[-1])
    except ValueError:
        return None
    return v if isinstance(v, dict) and "verdict" in v else None


def referee_lines(stdout: str, ids: list[str] | None = None) -> dict:
    """The scorer's per-case diagnose lines that are not `ok` (the cases it names). With the
    card's schedule (`ids`), a line counts only for a case in it, recognised by membership."""
    cases = [{"case": m.group(1), "exit": m.group(2), "detail": m.group(3)[:400]}
             for m in CASE_LINE.finditer(stdout) if m.group(3) != "ok" and (ids is None or m.group(1) in ids)]
    build = BUILD_LINE.search(stdout)
    return {"cases": cases[:8], "named_cases": len(cases),
            "build": (build.group(1) + build.group(2))[:300] if build else None}


def red_kind(v: dict | None, lines: dict) -> str:
    """How the referee went red: named-mismatch, named-malformed, case-exit, build, or not-red."""
    if not v or v.get("referee") != "red":
        return "not-red"
    if lines["build"]:
        return "build"
    for c in lines["cases"]:
        if c["exit"] == "0" and c["detail"].startswith("mismatch"):
            return "named-mismatch"
    for c in lines["cases"]:
        if c["exit"] == "0":
            return "named-malformed"
    if lines["cases"]:
        return "case-exit"
    return "red-unnamed"


# ---- receipts -----------------------------------------------------------------------------

class Prover:
    def __init__(self, root: Path, out: Path, scorer=run_scorer, clock=utc, host=None, full=False, log=print,
                 family_only=False, private_out=None):
        private_out = private_out or Path.home() / ".local/state/sprint-bench/private-receipts"
        self.private_out = receipt_io.archive_directory(private_out, root, out)
        self.family_only = family_only
        self.root, self.out, self.scorer, self.clock = root, out, scorer, clock
        self.host = receipt_io.neutral_host(host)  # a platform label, never the machine's name
        self.full, self.log = full, log
        self._lock = threading.Lock()
        try:
            self.commit = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True,
                                         text=True).stdout.strip()
        except OSError:
            self.commit = ""

    # -- bookkeeping

    def path(self, card: dict, name: str) -> Path:
        return self.out / card["language"] / card["feature"] / (name + ".json")

    @staticmethod
    def key(card: dict, ref_digest: str) -> dict:
        # A receipt is one card revision on one scorer from one reference: change the BASE, the
        # revision, the brief, the ledger, the pinned ledger digest or the scorer and it is another
        # receipt. Nothing made under a different value of any of these is ever reused.
        return {"base": card["base"], "revision": card["revision"],
                "brief_sha256": card["brief_sha256"], "cases_sha256": card["cases_sha256"],
                "pinned_cases_sha256": card["pinned_cases_sha256"],
                "case_list_sha256": card["case_list_sha256"],
                "scoring_sha256": card["scoring_sha256"], "reference_sha256": ref_digest}

    def verified_receipt(self, card: dict, name: str) -> tuple[dict, str] | None:
        """Return the private original and the SHA-256 of the exact public bytes verified."""
        if name not in COLUMNS + FAMILY_COLUMNS:
            return None
        try:
            candidate = receipt_io.read_regular(self.path(card, name))
            public = json.loads(candidate)
            if not isinstance(public, dict):
                return None
            archive = public.get("raw_sha256")
            if not receipt_io.text_matches(receipt_io.SHA256, archive):
                return None
            data = receipt_io.read_regular(self.private_out / (archive + ".json"))
            if receipt_io.digest(data) != archive:
                return None
            raw = json.loads(data)
            projected = receipt_io.project(card, name, raw, archive, COLUMNS + FAMILY_COLUMNS)
            if candidate != receipt_io.encode(projected):
                return None
            return raw, receipt_io.digest(candidate)
        except (OSError, AttributeError, KeyError, TypeError, ValueError):
            return None

    def existing(self, card: dict, name: str, ref_digest: str) -> dict | None:
        verified = self.verified_receipt(card, name)
        if verified and verified[0]["reference_sha256"] == ref_digest:
            return verified[0]
        return None

    def check_public(self, card: dict, name: str) -> str | None:
        """Return the SHA-256 that the publisher must match when selecting the public blob."""
        verified = self.verified_receipt(card, name)
        return verified[1] if verified else None

    def write(self, card: dict, name: str, receipt: dict) -> dict:
        data = receipt_io.encode(receipt)
        archive = receipt_io.digest(data)
        receipt_io.atomic_json(self.private_out / (archive + ".json"), data)
        public = receipt_io.project(card, name, receipt, archive, COLUMNS + FAMILY_COLUMNS)
        receipt_io.atomic_json(self.path(card, name), receipt_io.encode(public))
        return receipt

    def score(self, card: dict, files: dict[str, bytes]) -> dict:
        """Write the files into a fresh solution dir and run the scorer on it."""
        with tempfile.TemporaryDirectory(prefix="prove-solution-") as td:
            sol = Path(td) / "solution"
            sol.mkdir()
            write_solution(files, sol)
            started = time.monotonic()
            rc, stdout, stderr = self.scorer(self.root, card["card"], sol)
            seconds = round(time.monotonic() - started, 1)
        v = verdict_line(stdout)
        lines = referee_lines(stdout, card.get("case_ids"))
        return {"exit": rc, "seconds": seconds, "verdict": v, "referee_cases": lines,
                "red_kind": red_kind(v, lines),
                "output_tail": stdout[-TAIL:], "stderr_tail": stderr[-2000:]}

    def receipt(self, card: dict, name: str, ref_digest: str, files: dict[str, bytes], scored: dict,
                source: str, extra: dict | None = None) -> dict:
        r = {"receipt": name, "card": card["card"], "slot": card["slot"], "revision": card["revision"],
             "base": card["base"], **self.key(card, ref_digest), "panel": card["panel"],
             "panel_name": card["panel_name"], "host": self.host, "utc": self.clock(),
             "checkout": self.commit, "command": "./run.sh --diagnose " + card["card"] + " <solution>",
             "reference_source": source,
             "submitted": {k: sha256(files[k]) for k in sorted(files)}}
        r.update(extra or {})
        r.update(scored)
        return r

    # -- the steps

    def base_red(self, card: dict) -> dict:
        name = "base-red"
        have = self.existing(card, name, "empty")
        if have:
            return have
        scored = self.score(card, {})
        v = scored["verdict"] or {}
        # BASE must not pass, and for its own reason: the gate fails with a named test, and the
        # referee either reds (the stub does not build against the driver, or answers wrongly) or
        # holds as missing-output because the stub ends with its own nonzero exit and no reply
        # (the interpreted languages' stubs raise). Any other hold, or a timeout, is not a BASE proof.
        silent_stub = (v.get("referee") == "hold" and v.get("verdict") == "hold"
                       and "missing-output" in (v.get("referee_cause") or v.get("cause") or "")
                       and " exited " in (v.get("referee_cause") or v.get("cause") or ""))
        ok = v.get("gate") == "fail" and ((v.get("verdict") == "fail" and v.get("referee") == "red") or silent_stub)
        extra = {"expect": "gate fail; referee red, or held as missing-output with the stub's own nonzero exit",
                 "meets_bar": ok, "base_kind": "silent-stub" if silent_stub else ("red" if ok else "other")}
        self.log(f"{card['card']} base-red evaluated")
        return self.write(card, name, self.receipt(card, name, "empty", {}, scored, "empty solution dir", extra))

    def prove(self, card: dict, tree: Path, source: str) -> dict:
        """Every receipt for one card from one kept tree. Returns a summary row."""
        summary = {"card": card["card"]}
        summary["base-red"] = self.base_red(card)["verdict"]
        ref = read_reference(card, tree)
        digest = files_digest(ref)
        missing = [p for p in card["paths"] if p not in ref]
        name = "reference-green"
        r = self.existing(card, name, digest)
        if not r:
            scored = self.score(card, ref)
            v = scored["verdict"] or {}
            r = self.write(card, name, self.receipt(card, name, digest, ref, scored, source, {
                "expect": "verdict pass", "meets_bar": v.get("verdict") == "pass",
                "paths_missing_from_tree": missing}))
            self.log(f"{card['card']} reference-green evaluated")
        summary["reference-green"] = r["verdict"]
        if (r["verdict"] or {}).get("verdict") != "pass":
            summary["note"] = "the kept tree is not green under this scorer; no mutant or controls run"
            summary["base-red"] = receipt_io.statuses(summary["base-red"])
            summary["reference-green"] = receipt_io.statuses(summary["reference-green"])
            return summary
        self.alias(card, "control-good", r, "reference-green")
        mutant, mutant_files = self.mutant(card, ref, digest, source)
        summary["mutant-red"] = mutant.get("verdict") if mutant.get("found") else "none found"
        if mutant.get("found"):
            self.alias(card, "control-wrong", mutant, "mutant-red")
        family = self.full or self.first_in_language(card)
        for name, action in RUNTIME_CONTROLS:
            if (name in FAMILY or (self.family_only and name not in EVERY_CARD)) and not family:
                continue
            summary[name] = self.runtime_control(card, ref, digest, source, name, action)
        for name, kind in GATE_CONTROLS:
            if (name in FAMILY or (self.family_only and name not in EVERY_CARD)) and not family:
                continue
            summary[name] = self.gate_control(card, ref, digest, source, name, kind)
        if family and mutant_files:
            summary["control-duplicate-gate-forged-mutant"] = self.gate_control(
                card, mutant_files, digest, source, "control-duplicate-gate-forged-mutant", "gate-forged",
                on="the mutant-red submission (" + mutant.get("mutation", {}).get("diff", "") + ")")
        return {name: receipt_io.statuses(value) if isinstance(value, dict) else value
                for name, value in summary.items()}

    def first_in_language(self, card: dict) -> bool:
        """True when no other card of this language has the family controls yet (claimed under a lock)."""
        with self._lock:
            lang_dir = self.out / card["language"]
            marker = lang_dir / "FAMILY"
            if marker.is_file():
                return marker.read_text(encoding="utf-8").strip() == card["feature"]
            lang_dir.mkdir(parents=True, exist_ok=True)
            marker.write_text(card["feature"] + "\n", encoding="utf-8")
            return True

    def alias(self, card: dict, name: str, receipt: dict, of: str) -> None:
        r = dict(receipt)
        r["receipt"] = name
        r["same_run_as"] = of
        self.write(card, name, r)

    def mutant(self, card: dict, ref: dict[str, bytes], digest: str, source: str):
        name = "mutant-red"
        have = self.existing(card, name, digest)
        if have:
            files = None
            if have.get("found"):
                m = have["mutation"]
                files = dict(ref)
                files[m["file"]] = mutants.Mutation(**m["edit"]).apply(ref[m["file"]].decode()).encode()
            return have, files
        attempts, chosen, fallback = [], None, None
        pool = []
        for rel in implementation_files(card):
            if rel in ref:
                text = ref[rel].decode("utf-8", errors="replace")
                pool += [(rel, m) for m in mutants.candidates(text, card["language"], card["reasons"])]
        # runtime-file candidates first (implementation_files order), interleaved operators within each file
        for rel, m in pool[:MUTANT_TRIES]:
            files = dict(ref)
            files[rel] = m.apply(ref[rel].decode("utf-8")).encode()
            scored = self.score(card, files)
            v = scored["verdict"] or {}
            row = {"file": rel, "op": m.op, "diff": m.diff(), "verdict": v.get("verdict"), "gate": v.get("gate"),
                   "referee": v.get("referee"), "red_kind": scored["red_kind"],
                   "named": (scored["referee_cases"]["cases"] or [{}])[0].get("case"),
                   "cause": (v.get("cause") or "")[:240], "seconds": scored["seconds"]}
            attempts.append(row)
            self.log(f"{card['card']} mutant attempt {len(attempts)} evaluated")
            if scored["red_kind"] == "named-mismatch":
                chosen = (rel, m, files, scored)
                break
            if scored["red_kind"] == "named-malformed" and fallback is None:
                fallback = (rel, m, files, scored)  # kept only when no mutant gives a named mismatch
        chosen = chosen or fallback
        if not chosen:
            r = self.receipt(card, name, digest, ref, {"verdict": None}, source, {
                "found": False, "result": f"mutant-red: none found in {len(attempts)} tries",
                "candidates_available": len(pool), "attempts": attempts,
                "finding": "no mechanical mutant gave a clean referee red with a named case"
                           if attempts else "no mutation site in the implementation file"})
            self.log(f"{card['card']} mutant-red: none found ({len(attempts)} tries)")
            return self.write(card, name, r), None
        rel, m, files, scored = chosen
        v = scored["verdict"]
        r = self.receipt(card, name, digest, files, scored, source, {
            "found": True,
            "mutation": {"file": rel, "op": m.op, "line": m.line, "diff": m.diff(),
                         "edit": {"op": m.op, "line": m.line, "before": m.before, "after": m.after,
                                  "start": m.start, "old": m.old, "new": m.new}},
            "gate_caught_mutant": v.get("gate") == "fail",
            "named_case": scored["referee_cases"]["cases"][0],
            "attempts": attempts, "expect": "referee red with a named mismatched case",
            "meets_bar": scored["red_kind"] == "named-mismatch"})
        return self.write(card, name, r), files

    def runtime_control(self, card, ref, digest, source, name, action):
        target = next((p for p in implementation_files(card) if "/runtime/" in p and p in ref), None)
        edited = None
        if target:
            edited = transforms.inject(card["language"], ref[target].decode("utf-8"), action, card["slot"])
        if self.current(card, name, digest, target, edited):
            return self.current(card, name, digest, target, edited)
        if edited is None:
            r = self.receipt(card, name, digest, ref, {"verdict": None}, source, {
                "result": "no mechanical transform: " + transforms.unavailable(card["language"], action),
                "control": action, "family_receipt_needed": action != "twice"})
            self.write(card, name, r)
            return r["result"]
        files = dict(ref)
        files[target] = edited.encode()
        scored = self.score(card, files)
        r = self.receipt(card, name, digest, files, scored, source, {
            "control": action, "transform": transforms.describe(card["language"], action, card["slot"]),
            "edited_file": target, **judge_control(name, scored)})
        self.log(f"{card['card']} {name} evaluated")
        self.write(card, name, r)
        return r["verdict"]

    def current(self, card, name, digest, target, edited, files=None):
        """The stored receipt's verdict when it was made from this very transform, else None.

        A control receipt is redone when its transform changed (a new edited-file digest), or
        when it recorded that no transform existed and one exists now."""
        have = self.existing(card, name, digest)
        if not have:
            return None
        if edited is None:  # no transform now: keep a no-transform receipt, redo one made by an old transform
            return None if have.get("verdict") else have.get("result")
        sub = have.get("submitted", {})
        if have.get("verdict") and sub.get(target) == sha256(edited.encode()) and (
                files is None or all(sub.get(k) == sha256(v) for k, v in files.items() if k != target)):
            return have["verdict"]
        return None

    def gate_control(self, card, ref, digest, source, name, kind, on="the reference"):
        target = test_file(card)
        edited = transforms.gate(kind, ref[target].decode("utf-8"), card["tests"]) if target in ref else None
        if self.current(card, name, digest, target, edited, ref):
            return self.current(card, name, digest, target, edited, ref)
        if edited is None:
            r = self.receipt(card, name, digest, ref, {"verdict": None}, source, {
                "result": "test function not found for the gate transform", "control": kind})
            self.write(card, name, r)
            return r["result"]
        files = dict(ref)
        files[target] = edited.encode()
        scored = self.score(card, files)
        r = self.receipt(card, name, digest, files, scored, source, {
            "control": kind, "applied_to": on, "edited_file": target, **judge_control(name, scored)})
        self.log(f"{card['card']} {name} evaluated")
        self.write(card, name, r)
        return r["verdict"]


CONTRACT = {  # what each control must score now (panel 3, CHANGES.md); (verdict, words its cause must carry)
    "control-missing-silent": [("hold", "missing-output")],
    "control-duplicate-reply-twice": [("hold", "duplicate-result")],
    "control-duplicate-reply-extra": [("hold", "duplicate-result"), ("fail", "")],
    "control-duplicate-reply-verdict": [("fail", "")],
    "control-duplicate-reply-verdict-only": [("fail", "")],
    "control-missing-gate": [("hold", "gate incomplete")],
    "control-duplicate-gate-pass": [("hold", "terminal results")],
    "control-duplicate-gate-fail": [("hold", "terminal results")],
    # The gate is the solver's own test file (in every card's PATHS), so its result is
    # self-attested and a forged PASS pair is no stronger than an empty test (CHANGES.md panel 4,
    # finding F1). The referee decides: the forged gate on the reference passes because the
    # code is right, and on the mutant it must fail with a named mismatch. The mutant receipt is
    # the one that counts.
    "control-duplicate-gate-forged": [("pass", "")],
    "control-duplicate-gate-forged-mutant": [("fail", "mismatch")],
}
NOTES = {
    "control-duplicate-gate-forged": "the gate is not trusted; the referee decides (expected pass on the reference)",
    "control-duplicate-gate-forged-mutant": "the forged gate on wrong code: the referee must fail it with a named mismatch",
}


def judge_control(name: str, scored: dict) -> dict:
    """State what the scorer said against what the bar asks, without bending either."""
    v = scored["verdict"] or {}
    verdict, gate, referee = v.get("verdict"), v.get("gate"), v.get("referee")
    observed = f"verdict {verdict}, gate {gate}, referee {referee}"
    if scored["red_kind"] not in ("not-red",):
        observed += f" ({scored['red_kind']}"
        cases = scored["referee_cases"]["cases"]
        observed += (": " + cases[0]["case"] + " exit=" + cases[0]["exit"] + " " + cases[0]["detail"][:120]) if cases else ""
        observed += ")"
    if v.get("cause"):
        observed += "; cause: " + v["cause"][:200]
    # The record contract (CHANGES.md, panel 3): no record and two complete records hold;
    # one malformed reply (a forged verdict line alone or beside the reply) is a named red.
    # An extra JSON line is a second complete record in a direct slot (hold) and a malformed
    # token reply behind the line bridge (red); either is right, a pass never is.
    # Each entry: the verdicts allowed, and for a hold the words its cause must carry.
    asks = CONTRACT.get(name)
    ok = None
    if asks:
        cause = v.get("cause") or ""
        ok = any(verdict == want and (not words or words in cause) for want, words in asks)
    out = {"observed": observed,
           "bar_asks": " or ".join(want + (f" ({words})" if words else "") for want, words in asks) if asks else None,
           "matches_bar": ok}
    if name in NOTES:
        out["note"] = NOTES[name]
    if verdict == "pass" and name.startswith("control-") and name != "control-duplicate-gate-forged":
        out["finding"] = "a control submission scored pass"
    return out


# ---- watch mode ---------------------------------------------------------------------------

def finished(runs: Path) -> list[dict]:
    """Every attempt a runs file records as finished (any verdict): its kept tree is final."""
    out = []
    if not runs.is_file():
        return out
    for line in runs.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and isinstance(e.get("verdict"), str) and isinstance(e.get("card"), str):
            out.append(e)
    return out


ARM = re.compile(r"^(?P<arm>.+?)(?:-rerun\d+|-\d+)?\.json\.jsonl$")


def discover(runs_dir: Path, keep_root: Path) -> list[tuple[Path, Path]]:
    """(runs file, kept trees) for every arm's runs file in runs_dir, re-runs included:
    <arm>[-rerunN|-N].json.jsonl keeps its trees in keep_root/<arm>."""
    out = []
    for runs in sorted(runs_dir.glob("*.json.jsonl")):
        m = ARM.match(runs.name)
        if m:
            out.append((runs, keep_root / m.group("arm")))
    return out


def passes(runs: Path) -> list[dict]:
    return [e for e in finished(runs) if e["verdict"] == "pass"]


def watch(prover: Prover, pairs: list[tuple[Path, Path]], langs: set[str] | None, jobs: int,
          poll: float = 60, once: bool = False, sleep=time.sleep) -> dict:
    """Prove every card from the kept trees as their attempts finish, until one tree is green.

    A card's candidates are the kept trees of every finished attempt in the watched runs
    files: attempts the sweep scored pass first, then the rest (a sweep verdict can be wrong:
    an environment fault scored as a fail). Trees are tried one at a time per card, each once
    for its PATHS digest; a card stops at its first green reference. A tree that changes
    (a re-run kept over it) is tried again."""
    tried: set[tuple[str, str]] = set()
    green: set[str] = set()
    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = {}
        while True:
            entries = []
            for runs, keep in (pairs() if callable(pairs) else pairs):
                for e in finished(runs):
                    entries.append((e["verdict"] != "pass", e, runs, keep))
            entries.sort(key=lambda t: t[0])  # stable: sweep passes first, file order kept
            for _, e, runs, keep in entries:
                card = e["card"]
                lang = card.split("/")[0]
                if card in green or card in futures or (langs and lang not in langs):
                    continue
                tree = keep / f"{lang}_{e.get('slot', '')}"
                if not tree.is_dir():
                    continue
                try:
                    c = load_card(prover.root, card)
                except (OSError, StopIteration, AttributeError, ValueError):
                    prover.log("A watched card could not be loaded")
                    continue
                key = (card, files_digest(read_reference(c, tree)))
                if key in tried:
                    continue
                tried.add(key)
                futures[card] = pool.submit(prover.prove, c, tree, f"{runs.name} {tree}")
            for card, f in list(futures.items()):
                if f.done():
                    try:
                        results[card] = f.result()
                    except Exception:  # one failed proof does not stop the other cards
                        results[card] = {"card": card, "error": "proof failed"}
                        prover.log("A watched proof failed")
                    if ((results[card].get("reference-green") or {}).get("verdict")) == "pass":
                        green.add(card)
                    del futures[card]
            if once and not futures and all(
                    (e["card"] in green or (langs and e["card"].split("/")[0] not in langs)
                     or not (keep / f"{e['card'].split('/')[0]}_{e.get('slot', '')}").is_dir()
                     or (e["card"], files_digest(read_reference(load_card(prover.root, e["card"]),
                                                                keep / f"{e['card'].split('/')[0]}_{e.get('slot', '')}")))
                     in tried)
                    for _, e, runs, keep in entries):
                return results
            sleep(poll if not once else 0.05)


# ---- summary ------------------------------------------------------------------------------

COLUMNS = ["base-red", "reference-green", "mutant-red", "control-good", "control-wrong",
           "control-missing-silent", "control-duplicate-reply-twice", "control-missing-gate",
           "control-duplicate-gate-pass", "control-duplicate-reply-extra", "control-duplicate-reply-verdict"]
FAMILY_COLUMNS = ["control-duplicate-gate-fail", "control-duplicate-gate-forged",
                  "control-duplicate-gate-forged-mutant", "control-duplicate-reply-verdict-only"]
BAR = ["base-red", "reference-green", "mutant-red", "control-good", "control-wrong",
       "control-missing-silent", "control-duplicate-reply-twice"]


def cell(r: dict | None) -> str:
    if r is None:
        return ""
    if r.get("stale"):
        return "stale"
    if r.get("receipt") == "mutant-red" and not r.get("found"):
        return "none found"
    v = r.get("verdict")
    if not v:
        return "n/a"
    try:
        status = receipt_io.statuses(v)
    except ValueError:
        return "invalid"
    word = status["verdict"]
    if r.get("receipt") == "base-red" and not r.get("meets_bar"):
        word += f" (gate {v.get('gate')}, referee {v.get('referee')})"
    if r.get("receipt") == "mutant-red" or r.get("receipt") == "control-wrong":
        word += " (gate " + str(v.get("gate")) + ")"
        if r.get("red_kind") == "named-malformed":
            word += " malformed"
    elif r.get("receipt", "").startswith("control-") and word != "pass":
        word += {"named-mismatch": " named", "named-malformed": " named", "case-exit": " named-exit"}.get(
            r.get("red_kind", ""), "")
        if word.startswith("hold"):
            cause = v.get("cause") if isinstance(v.get("cause"), str) else ""
            for key in ("missing-output", "duplicate-result", "terminal results", "gate incomplete"):
                if r.get("reason_kind") == key or key in cause:
                    word += " " + key
                    break
    if r.get("matches_bar") is False:
        word += " **≠bar**"
    return word


def meets(name: str, r: dict | None) -> bool:
    """One bar receipt as the bar asks it (perfection/README.md items 1 and 2), on the current tree."""
    if not r or r.get("stale") or not r.get("verdict"):
        return False
    v = r["verdict"]
    if name == "base-red":
        return bool(r.get("meets_bar"))
    if name in ("reference-green", "control-good"):
        return v.get("verdict") == "pass"
    if name in ("mutant-red", "control-wrong"):
        return bool(r.get("found")) and v.get("verdict") == "fail" and r.get("red_kind") == "named-mismatch"
    return bool(r.get("matches_bar"))


IDENTITY = ("base", "revision", "brief_sha256", "cases_sha256", "pinned_cases_sha256")


def fresh(receipt: dict, scoring: str, row: dict) -> bool:
    """True when a receipt was made for exactly this card revision on exactly this scorer:
    the same BASE, revision, brief, ledger, pinned ledger digest and scorer digest."""
    return receipt.get("scoring_sha256") == scoring and all(
        k in receipt and receipt[k] == row[k] for k in IDENTITY)


def same_reference(got: dict) -> bool:
    """The six reference-dependent bar receipts must come from ONE reference.

    reference-green, mutant-red, control-good, control-wrong, control-missing-silent and
    control-duplicate-reply-twice each record the digest of the reference they were made from.
    A card counts only when all six name the same, real reference: receipts of different
    submissions never add up to one card's proof. base-red is checked apart: it must be the
    empty submission."""
    base = got.get("base-red") or {}
    if base.get("reference_sha256") != "empty" or base.get("submitted"):
        return False
    digests = {(got.get(name) or {}).get("reference_sha256") for name in BAR if name != "base-red"}
    return len(digests) == 1 and re.fullmatch(r"[0-9a-f]{64}", next(iter(digests)) or "") is not None


def current_digests(root: Path) -> tuple[str, dict]:
    """(scoring_sha256, {card: cases_sha256, brief_sha256}) computed from the tree itself, not panel.json."""
    sys.path.insert(0, str(root / "scoring"))
    import panel  # noqa: E402  (the scorer's own digest functions; nothing is run)
    rows = {r["card"]: r for r in panel.card_rows()}
    return panel.scoring_digest(), rows


def summary(out: Path, root: Path = ROOT) -> str:
    """PERFECTION receipts table: one row per card, one cell per receipt (verdict as the scorer gave it)."""
    scoring, rows = current_digests(root)
    cards = [f"{p.parent.name}/{p.stem}" for p in sorted((root / "cards").glob("*/*.md"))]
    table = ["| card | " + " | ".join(c.replace("control-", "c-") for c in COLUMNS) + " |",
             "|" + "---|" * (len(COLUMNS) + 1)]
    family_rows, per_lang = [], {}
    for card in cards:
        lang, stem = card.split("/")
        d = out / lang / stem
        got = {}
        for name in COLUMNS + FAMILY_COLUMNS:
            f = d / (name + ".json")
            r = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
            if r is not None and not fresh(r, scoring, rows[card]):
                r = dict(r, stale=True)
            got[name] = r
        table.append(f"| {card} | " + " | ".join(cell(got[c]) for c in COLUMNS) + " |")
        if any(got[c] for c in FAMILY_COLUMNS):
            family_rows.append(f"| {card} | " + " | ".join(cell(got[c]) for c in FAMILY_COLUMNS) + " |")
        n = per_lang.setdefault(lang, {"cards": 0, "all": 0, **{b: 0 for b in BAR}})
        n["cards"] += 1
        ok = [meets(b, got[b]) for b in BAR]
        for b, k in zip(BAR, ok):
            n[b] += k
        n["all"] += all(ok) and same_reference(got)
        if all(ok) and not same_reference(got):
            table[-1] += " receipts are from different references: not counted |"
    head = ["| language | cards | all seven | " + " | ".join(b.replace("control-", "c-") for b in BAR) + " |",
            "|" + "---|" * (len(BAR) + 3)]
    for lang in sorted(per_lang):
        n = per_lang[lang]
        head.append(f"| {lang} | {n['cards']} | **{n['all']}** | " + " | ".join(str(n[b]) for b in BAR) + " |")
    t = {k: sum(n[k] for n in per_lang.values()) for k in ["cards", "all", *BAR]}
    head.append(f"| total | {t['cards']} | **{t['all']}** | " + " | ".join(str(t[b]) for b in BAR) + " |")
    lines = ["# Proof and control receipts", "",
             "Generated by `python3 perfection/prove.py --summary` from the receipts in this directory, checked "
             f"against this tree's own digests (scorer `{scoring[:12]}…`; a receipt made under another scorer, "
             "brief or case ledger shows `stale` and counts for nothing). Each cell is the scorer's verdict "
             "(pass / fail / hold / timeout, kept apart); `named` means the referee named the case; a hold names "
             "its cause; `n/a` means the control has no mechanical form for that language (see the receipt); "
             "`≠bar` marks a control that did not score what the contract asks (`prove.py` CONTRACT). "
             "Empty: no receipt yet (no green reference for the card).", "",
             "## Cards with every bar receipt", "",
             "The seven: base-red (gate fail, referee red); reference-green (pass); mutant-red and control-wrong "
             "(fail, referee red with a named mismatched case); control-good (pass); control-missing-silent "
             "(hold, missing-output); control-duplicate-reply-twice (hold, duplicate-result).", ""] + head + [
             "", "## Every card", ""] + table
    lines += ["", "## Family controls (first proved card of each language)", "",
              "| card | " + " | ".join(c.replace("control-", "c-") for c in FAMILY_COLUMNS) + " |",
              "|" + "---|" * (len(FAMILY_COLUMNS) + 1)] + family_rows
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--card")
    ap.add_argument("--tree", type=Path)
    ap.add_argument("--source", default="")
    ap.add_argument("--out", type=Path, default=HERE / "receipts")
    ap.add_argument("--check-public", nargs="+", choices=COLUMNS + FAMILY_COLUMNS,
                    help="verify named public receipts against their private archives; requires --card")
    ap.add_argument("--private-out", type=Path,
                    help="raw diagnostics and replay state outside the checkout (default ~/.local/state/sprint-bench/private-receipts)")
    ap.add_argument("--watch", nargs=2, action="append", metavar=("RUNS_JSONL", "KEEP_DIR"))
    ap.add_argument("--watch-dir", nargs=2, metavar=("RUNS_DIR", "KEEP_ROOT"),
                    help="watch every <arm>[-rerunN|-N].json.jsonl in RUNS_DIR, trees in KEEP_ROOT/<arm>")
    ap.add_argument("--base", action="store_true", help="base-red for every card of --langs")
    ap.add_argument("--langs", default="")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--full", action="store_true", help="every control on every card")
    ap.add_argument("--family-only", action="store_true",
                    help="item-2 controls only on the first card of each language (a loaded host)")
    ap.add_argument("--once", action="store_true", help="watch: stop when nothing is left to do")
    ap.add_argument("--summary", action="store_true", help="write <out>/SUMMARY.md from the receipts")
    a = ap.parse_args(argv)
    langs = set(filter(None, a.langs.split(","))) or None
    prover = Prover(ROOT, a.out, full=a.full, family_only=a.family_only, private_out=a.private_out,
                    log=lambda s: print(f"{utc()} {s}", flush=True))
    if a.check_public:
        if not a.card:
            ap.error("--check-public requires --card")
        card = load_card(ROOT, a.card)
        approved = []
        for name in a.check_public:
            digest = prover.check_public(card, name)
            if digest is None:
                print(f"{card['card']} {name}: rejected", file=sys.stderr)
                return 1
            approved.append(f"{digest}  {card['card']}/{name}.json")
        print("\n".join(approved))
        return 0
    if a.summary:
        (a.out / "SUMMARY.md").write_text(summary(a.out), encoding="utf-8")
        return 0
    if a.watch or a.watch_dir:
        fixed = [(Path(r), Path(k)) for r, k in (a.watch or [])]
        rd = [Path(x) for x in a.watch_dir] if a.watch_dir else None
        watch(prover, (lambda: fixed + discover(*rd)) if rd else fixed, langs, a.jobs, once=a.once)
        return 0
    if a.base:
        cards = [f"{p.parent.name}/{p.stem}" for p in sorted((ROOT / "cards").glob("*/*.md"))
                 if not langs or p.parent.name in langs]
        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            list(pool.map(lambda c: prover.base_red(load_card(ROOT, c)), cards))
        return 0
    if not a.card:
        ap.error("--card, --base or --watch is required")
    card = load_card(ROOT, a.card)
    if not a.tree:
        prover.base_red(card)
        return 0
    result = prover.prove(card, a.tree, a.source or str(a.tree))
    print(json.dumps({name: receipt_io.statuses(value) for name, value in result.items()
                      if name in COLUMNS + FAMILY_COLUMNS and isinstance(value, dict)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
