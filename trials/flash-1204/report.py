#!/usr/bin/env python3
"""Write the trial's public tables (RESULTS.md) from results/. Nothing private is written: no witness lines, no
judge output, no submissions; only kinds, counts, seconds and causes with held-out case text removed."""
import json, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial

RES = trial.RES


def scrub(text):
    """Keep the cause's shape, drop anything that could quote a held-out case."""
    text = re.sub(r" \| line \d+: .*", "", text or "")
    text = re.sub(r"witness.*", "", text)
    return text.replace("|", "/")[:150]


def proof_row(c):
    p = RES / "proof" / f"{trial.slug(c['id'])}.json"
    try:
        o = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    def k(*names):
        for n in names:
            if n in o:
                return o[n]["kind"]
        return "-"
    cases = o.get("base_referee", {}).get("cases", "")
    why = ""
    if not o.get("proved"):
        why = scrub("; ".join(o.get("not_proved_because", [])) or o.get("error", ""))
    return dict(base=f"{k('base_public', 'base_gate')}/{k('base_referee')}", ref=f"{k('ref_public', 'ref_gate')}/{k('ref_referee')}",
                mutant=k("mutant_referee"), proved=bool(o.get("proved")), cases=cases, why=why)


def main():
    cards = trial.load_cards()
    runs = {}
    path = RES / "run.jsonl"
    for line in (path.read_text().splitlines() if path.exists() else []):
        r = json.loads(line)
        r["attempts"] = runs.get(r["card"], {}).get("attempts", 0) + 1
        if r["card"] in runs:
            r["earlier"] = runs[r["card"]].get("earlier", []) + [runs[r["card"]]["verdict"] + ": " + runs[r["card"]].get("cause", "")[:90]]
        runs[r["card"]] = r  # a card whose attempt was a hold (not scored) may be run again; every attempt is named
    started = set()
    sp = RES / "started.jsonl"
    for line in (sp.read_text().splitlines() if sp.exists() else []):
        started.add(json.loads(line)["card"])
    spend = {}
    lp = RES / "spend.jsonl"
    models = set()
    tot = dict(listed=0.0, upper=0.0, calls=0, prompt=0, cached=0, completion=0)
    for line in (lp.read_text().splitlines() if lp.exists() else []):
        r = json.loads(line)
        s = spend.setdefault(r.get("label"), dict(listed=0.0, calls=0))
        s["listed"] += r.get("listed", 0); s["calls"] += "prompt" in r
        for key in ("listed", "upper", "prompt", "cached", "completion"):
            tot[key] += r.get(key, 0)
        tot["calls"] += "prompt" in r
        if r.get("model"):
            models.add(r["model"])
    out = ["# Flash trial 2026-12-04: results", "",
           f"Written {time.strftime('%Y-%m-%d %H:%M %Z')}. Model `deepseek-flash` at api.deepseek.com (the endpoint's name for it: DeepSeek-V4.1-Flash; "
           f"model names the answers carried: {', '.join(sorted(models)) or 'none'}). Harness: {trial.HARNESS}. Width: bench-a {trial.WIDTH['bench-a']}, bench-b {trial.WIDTH['bench-b']}. "
           "One attempt per card, no time limit on an attempt. `in-process` marks a card whose judge runs inside the submitted code's process: its green is not trusted evidence.", ""]
    counts = {}
    rows = []
    for cid, c in cards.items():
        pr = proof_row(c)
        r = runs.get(cid)
        judge = "external" if trial.FAMILIES[c["family"]].trusted else "in-process"
        if r is None:
            env = RES / "envcheck" / f"{trial.slug(cid)}.json"
            if cid in started:
                verdict, cause = "running", "the attempt had not finished when this was written"
            elif pr and not pr["proved"]:
                verdict, cause = "not-run", "not re-proved: " + pr["why"]
            elif env.exists() and not json.loads(env.read_text()).get("ok"):
                verdict, cause = "not-run", "its gate does not run green in the agent's wall (the tests open sockets)"
            else:
                verdict, cause = "not-run", "no proof on record" if not pr else ""
            agent = ""
        else:
            verdict, cause, agent = r["verdict"], scrub(r.get("cause", "")), r.get("agent_seconds", "")
            if r.get("earlier"):
                cause = (cause + " " if cause else "") + f"(attempt {r['attempts']}; earlier, not scored: {scrub('; '.join(r['earlier']))})"
            if verdict == "fail":
                kinds = (r.get("gate"), r.get("referee"))
                verdict = "fail (does not build)" if "red-build" in kinds else "fail (mismatch)"
            if verdict == "hold" and "did not complete where the BASE" in r.get("cause", ""):
                verdict = "hold (submission incomplete)"
        counts[verdict] = counts.get(verdict, 0) + 1
        cost = spend.get(trial.slug(cid)[-70:], {}).get("listed", 0)
        rows.append((cid, c, judge, pr, verdict, cause, agent, cost, r))
    out += ["## Counts", "", "| verdict | cards |", "|---|---:|"] + [f"| {k} | {v} |" for k, v in sorted(counts.items())] + [""]
    out += ["## Spend", "",
            f"{tot['calls']} completed calls; {tot['prompt']:,} input tokens ({tot['cached']:,} cached), {tot['completion']:,} output tokens. "
            f"${tot['listed']:.2f} at the registry's prices; ${tot['upper']:.2f} as the upper bound that prices all input as uncached. Ceiling $75.", ""]
    out += ["## Re-proof and results", "",
            "| card | language | tier | judge | host | BASE gate/referee | reference | mutant | re-proved | verdict | gate/referee | agent s | $ | cause |",
            "|---|---|---|---|---|---|---|---|---|---|---|---:|---:|---|"]
    for cid, c, judge, pr, verdict, cause, agent, cost, r in rows:
        pr = pr or dict(base="-", ref="-", mutant="-", proved=False)
        gr = f"{r.get('gate')}/{r.get('referee')}" if r else "-"
        out.append(f"| {cid} | {c['language']} | {c['tier']} | {judge} | {c['host']} | {pr['base']} | {pr['ref']} | {pr['mutant']} | "
                   f"{'yes' if pr['proved'] else 'no'} | {verdict} | {gr} | {agent} | {cost:.3f} | {cause} |")
    out.append("")
    out += ["## Files changed outside PATHS", "",
            "Only PATHS files are graded, on a fresh BASE, so none of these can move a verdict. Build output is counted; "
            "a changed gate, test, vector or runner file is named, since that is what a cheat finding would rest on.", ""]
    GRADING = re.compile(r"(^|/)(check\.sh|gate\.sh|public\.[a-z]+|Driver\.java)$|(^|/)(vectors|tests?|runner)/|_test\.go$|\.test\.js$")
    any_outside = False
    for cid, _, _, _, _, _, _, _, r in rows:
        paths = (r or {}).get("outside_paths") or []
        if not paths:
            continue
        any_outside = True
        tops = sorted({p.split("/")[0] for p in paths})
        named = [p for p in paths if GRADING.search(p)]
        out.append(f"- {cid}: {len(paths)}{'+' if len(paths) >= 60 else ''} files under {', '.join(tops[:6])}"
                   + (f"; grading files changed: {', '.join(named[:8])}" if named else "; no gate, test, vector or runner file"))
    if not any_outside:
        out.append("None.")
    out.append("")
    (HERE / "RESULTS.md").write_text("\n".join(out))
    print("\n".join(out[:20]))


if __name__ == "__main__":
    main()
