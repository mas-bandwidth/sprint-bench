#!/usr/bin/env python3
"""Run the whole sprint-bench card set against an endpoint, at width.

  ./bench --width 8 --api openai --base-url https://endpoint --model NAME
  ./bench --width 2 --lang python2 --limit 2 --api anthropic ...

For each card, one agent attempt is made in a fresh export of the card's
pinned schema BASE: the stock harness (below) asks the endpoint for the
complete contents of the card's PATHS files, writes them, and the card's
public gate and referee score the result, exactly as ./run.sh scores a
hand-made solution. Cards run `width` at a time. The report is the
per-language table of cards passed, the wall time, and passing cards
per hour at that width — the number this benchmark exists to measure.

The stock harness (bench-harness v1) is deliberately small so results
are comparable: one greedy (temperature 0) completion per card, no
retries, no tools, which must answer with one JSON object mapping each
PATHS file to its complete new contents. Anything else grades no code:
a hold with cause harness-reply, never a fail. To use a real agent harness instead, pass
--harness-command 'cmd': it is run once per card inside the candidate
tree with the card brief on stdin, and whatever files it leaves are
scored. Comparability rule: report the harness (name and version, or
the command), the model, and the width with every score; scores from
different harnesses are not comparable.

Endpoints: --api openai posts to <base-url>/v1/chat/completions,
--api anthropic to <base-url>/v1/messages. The API key comes from the
environment variable named by --api-key-env (default OPENAI_API_KEY or
ANTHROPIC_API_KEY by --api). Results land in bench-results.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scoring"))
import run_card  # noqa: E402
import toolchains  # noqa: E402


def parse_paths(body: str) -> list[str]:
    m = re.search(r"^PATHS: (.+)$", body, re.M)
    return [p.strip() for p in m.group(1).split(",")] if m else []


def call_endpoint(args, system: str, user: str) -> str:
    key = os.environ.get(args.api_key_env, "")
    base = args.base_url.rstrip("/")
    if base.endswith("/v1"):
        base = base[: -len("/v1")]
    if args.api == "openai":
        url = base + "/v1/chat/completions"
        payload = {"model": args.model, "temperature": 0,
                   "messages": [{"role": "system", "content": system},
                                {"role": "user", "content": user}]}
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
    else:
        url = base + "/v1/messages"
        payload = {"model": args.model, "temperature": 0, "max_tokens": 32000,
                   "system": system,
                   "messages": [{"role": "user", "content": user}]}
        headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01"}
        if key:
            headers["x-api-key"] = key
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=args.card_timeout or None) as resp:
        data = json.loads(resp.read())
    if args.api == "openai":
        return data["choices"][0]["message"]["content"]
    return "".join(part.get("text", "") for part in data.get("content", []))


STOCK_SYSTEM = (
    "You are a coding agent solving one stand-alone task. Answer with exactly one JSON "
    "object and no other text: keys are repository-relative file paths, values are the "
    "complete new contents of each file. Produce every file the task's PATHS line names."
)


def stock_solution(args, brief: str, paths: list[str]) -> dict:
    user = ("PATHS: " + ", ".join(paths) + "\n\n" + brief)
    reply = call_endpoint(args, STOCK_SYSTEM, user)
    reply = reply.strip()
    if reply.startswith("```"):
        reply = reply.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        files = json.loads(reply)
    except ValueError as exc:
        raise ReplyError("the reply is not JSON") from exc
    if not isinstance(files, dict) or not files:
        raise ReplyError("the reply is not a file map")
    for name, content in files.items():
        if (name not in paths or Path(name).is_absolute()
                or any(part in ("", ".", "..", ".git") for part in name.split("/"))
                or not isinstance(content, str)):
            raise ReplyError("the file map must contain only declared PATHS with text values")
    return files


class ReplyError(Exception):
    """The endpoint answered, and the answer is not the one JSON file map the stock harness requires."""


OUTPUT_TAIL = 6000


def tail(text: str) -> str:
    return text if len(text) <= OUTPUT_TAIL else "...[cut]...\n" + text[-OUTPUT_TAIL:]


def run_one(args, card_path: Path) -> dict:
    meta = run_card.parse_card(card_path)
    lang, slot = meta["language"], meta["slot"]
    body = card_path.read_text(encoding="utf-8").split("\n---\n", 1)[1]
    started = time.time()
    # Three states are kept apart: whether a submission was made (the harness's
    # side), what the gate said and what the referee said (the scorer's side).
    # The verdict is drawn from them; none of them stands in for another.
    outcome = {"card": meta.get("card_id", f"{lang}/{card_path.stem}"), "slot": slot,
               "revision": int(meta.get("revision", 1)), "passed": False, "verdict": "hold",
               "cause": "", "submission": "none", "harness_exit": None,
               "gate_exit": None, "gate": "not-run", "referee": "not-run", "error": ""}
    limit = args.card_timeout or None  # 0 means no time limit
    if "library" in meta:
        import port_adapter
        held = port_adapter.preflight(meta)
    elif meta.get("family") == "policy":
        held = ""
    else:
        held = toolchains.hold_reason(lang)
    if held:
        # never spend an attempt, or a red, on a machine that cannot score the card
        outcome["cause"] = held
        outcome["submission"] = "none: not attempted, the toolchain is absent"
        outcome["seconds"] = 0.0
        return outcome
    try:
        with tempfile.TemporaryDirectory(prefix="sprint-bench-card-") as td:
            candidate = Path(td) / "candidate"
            run_card.export_card(meta, candidate)
            try:
                if args.harness_command:
                    # the agent gets the same toolchain environment the gate and the
                    # referee get, so its own DONE-WHEN runs see what the scorer sees
                    ran = subprocess.run(args.harness_command, shell=True, cwd=candidate,
                                         env=run_card.toolchain_env(),
                                         input=card_path.read_text(encoding="utf-8"),
                                         text=True, errors="replace", timeout=limit, capture_output=True)
                    outcome["harness_exit"] = ran.returncode
                    if ran.returncode != 0:
                        outcome["submission"] = f"none: harness launch or run failed (exit {ran.returncode})"
                        # a harness that could not start, crashed or was killed made no
                        # attempt: the tree is not scored, and BASE is never graded as the model
                        outcome["cause"] = (f"harness command exited {ran.returncode}; no attempt to score: "
                                            + ((ran.stderr or "").strip().splitlines() or [""])[-1][:200])
                        outcome["seconds"] = round(time.time() - started, 1)
                        return outcome
                else:
                    files = stock_solution(args, card_path.read_text(encoding="utf-8"),
                                           parse_paths(body))
                    sol = Path(td) / "solution"
                    for rel, content in files.items():
                        dst = sol / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_text(content, encoding="utf-8")
                    run_card.overlay(sol, candidate)
            except (subprocess.TimeoutExpired, TimeoutError):
                # a timeout is its own category: the attempt is not scored, and it is no failure
                outcome["verdict"] = "timeout"
                outcome["submission"] = "none: the attempt ran out of time"
                outcome["cause"] = f"the attempt exceeded --card-timeout {args.card_timeout}"
                outcome["seconds"] = round(time.time() - started, 1)
                return outcome
            except ReplyError as exc:
                # no code was graded: the stock harness's reply never reached the scorer. A hold
                # with cause harness-reply, never a fail (a fail is code that finished red).
                outcome["verdict"] = "hold"
                outcome["submission"] = "none: the model's reply is not a file map"
                outcome["cause"] = f"harness-reply: {exc}"
                outcome["seconds"] = round(time.time() - started, 1)
                return outcome
            outcome["submission"] = "made"
            # a verdict always carries its reason: the gate's own output and the
            # referee's per-case detail, the last OUTPUT_TAIL characters of each
            scored = run_card.score_candidate(meta, candidate, diagnose=True, gate_timeout=limit,
                                              referee_timeout=limit * 4 if limit else None)
            if args.keep_candidates:
                keep = Path(args.keep_candidates) / f"{lang}_{slot}"
                keep.parent.mkdir(parents=True, exist_ok=True)
                shutil.rmtree(keep, ignore_errors=True)
                run_card.copy_submission(candidate, keep)
            for key in ("gate_exit", "gate", "gate_cause", "referee", "referee_case", "referee_cause", "referee_red_kind", "referee_diagnostic",
                        "verdict", "cause", "fail_kind"):
                outcome[key] = scored.get(key, "")
            outcome["gate_output"] = tail(scored["gate_output"])
            outcome["referee_output"] = tail(scored["referee_output"])
            outcome["passed"] = scored["verdict"] == "pass"
    except Exception as exc:  # one card's trouble never stops the bench, and is never a red
        outcome["error"] = f"{type(exc).__name__}: {exc}"[:300]
        outcome["cause"] = "runner error: " + outcome["error"]
        if outcome["submission"] == "none":
            outcome["submission"] = "none: the runner failed before a submission existed"
    outcome["seconds"] = round(time.time() - started, 1)
    return outcome


def summary_counts(results):
    """pass / fail / hold / timeout apart; the fails by named kind; and how many fails are
    mismatches (the only red that is a card-proof witness). Holds and timeouts are never fails."""
    counts = {v: sum(1 for r in results if r.get("verdict") == v) for v in ("pass", "fail", "hold", "timeout")}
    kinds: dict[str, int] = {}
    for r in results:
        if r.get("verdict") == "fail":
            kind = r.get("fail_kind")
            if kind is None:
                kind = run_card.fail_kind(r)
            kinds[kind or "unnamed"] = kinds.get(kind or "unnamed", 0) + 1
    witnesses = sum(1 for r in results if r.get("verdict") == "fail" and run_card.proof_witness(r))
    return counts, dict(sorted(kinds.items())), witnesses


def summary_line(counts, kinds, witnesses):
    named = ", ".join(f"{k} {n}" for k, n in kinds.items()) or "none"
    return (f"failed {counts['fail']} (code that finished red, by kind: {named}; "
            f"{witnesses} witnessed mismatch), held {counts['hold']} (not graded or not finished; "
            f"never a fail), timed out {counts['timeout']} (never a fail)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--width", type=int, default=8,
                    help="cards attempted at once (default 8)")
    ap.add_argument("--api", choices=("openai", "anthropic"), required=True,
                    help="endpoint style: openai posts to <base-url>/v1/chat/completions, "
                         "anthropic to <base-url>/v1/messages")
    ap.add_argument("--base-url", required=True,
                    help="endpoint root, with or without a trailing /v1 (both accepted)")
    ap.add_argument("--model", required=True, help="model name sent to the endpoint")
    ap.add_argument("--api-key-env", default="",
                    help="environment variable holding the API key (default OPENAI_API_KEY "
                         "or ANTHROPIC_API_KEY); when it is unset no key is sent, which "
                         "suits local endpoints")
    ap.add_argument("--harness-command", default="",
                    help="external agent command run once per card in the candidate tree "
                         "(default: the stock bench-harness v1)")
    ap.add_argument("--lang", default="", help="only this language's cards")
    ap.add_argument("--limit", type=int, default=0,
                    help="only the first N cards in alphabetical order (default: all)")
    ap.add_argument("--cards", default="",
                    help="comma-separated cards to run, as language/feature (overrides --limit)")
    ap.add_argument("--card-timeout", type=int, default=900,
                    help="seconds bounding one attempt's call and gate (default 900; 0 for no "
                         "limit). An attempt that runs out of time is reported as a timeout, "
                         "never as a failure")
    ap.add_argument("--keep-candidates", metavar="DIR", default="",
                    help="copy each attempt's candidate tree to DIR/<language>_<slot> after scoring "
                         "(for ./run.sh --diagnose and referee debugging)")
    ap.add_argument("--out", default="bench-results.json",
                    help="results file (default bench-results.json)")
    args = ap.parse_args()
    if not args.api_key_env:
        args.api_key_env = "OPENAI_API_KEY" if args.api == "openai" else "ANTHROPIC_API_KEY"

    cards = sorted((ROOT / "cards").rglob("*.md"))
    if args.lang:
        cards = [c for c in cards if run_card.parse_card(c)["language"] == args.lang]
    if args.cards:
        wanted = set(args.cards.split(","))
        cards = [c for c in cards if c.relative_to(ROOT / "cards").with_suffix("").as_posix() in wanted]
    elif args.limit:
        cards = cards[: args.limit]
    if not cards:
        print("no cards selected", file=sys.stderr)
        return 2

    try:
        panel = run_card.panel_id()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    harness = args.harness_command or "bench-harness v1 (stock, one greedy completion)"
    print(f"bench: {len(cards)} cards at width {args.width}, model {args.model}, harness: {harness}")
    started = time.time()
    with ThreadPoolExecutor(max_workers=args.width) as pool:
        def one(c):
            r = run_one(args, c)
            # each verdict is written as it finishes, so a stopped run keeps its results
            with open(args.out + ".jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(r) + "\n")
            return r
        results = list(pool.map(one, cards))
    wall = time.time() - started

    by_lang: dict[str, list[int]] = {}
    for r in results:
        lang = r["card"].split("/")[0]
        by_lang.setdefault(lang, [0, 0])
        by_lang[lang][1] += 1
        by_lang[lang][0] += 1 if r["passed"] else 0
    passed = sum(1 for r in results if r["passed"])
    print(f"\n| Language | Passed | Cards |")
    print(f"|---|---:|---:|")
    for lang in sorted(by_lang):
        ok, total = by_lang[lang]
        print(f"| {lang} | {ok} | {total} |")
    hours = wall / 3600
    counts, kinds, witnesses = summary_counts(results)
    print(f"\npassed {passed}/{len(results)} cards in {wall:.0f}s at width {args.width}: "
          f"{passed / hours:.2f} passing cards per hour")
    print(summary_line(counts, kinds, witnesses))
    report = {"model": args.model, "api": args.api, "width": args.width, "harness": harness,
              "panel": panel,
              "wall_seconds": round(wall, 1), "passed": passed, "cards": len(results),
              "failed": counts["fail"], "held": counts["hold"], "timed_out": counts["timeout"],
              "fail_kinds": kinds, "mismatch_witnesses": witnesses,
              "passing_cards_per_hour": round(passed / hours, 3) if hours else 0,
              "results": results}
    Path(args.out).write_text(json.dumps(report, indent=1) + "\n")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
