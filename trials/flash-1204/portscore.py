#!/usr/bin/env python3
"""Trial scorer for port cards. The judging rules are the corpus's own (ports/<library>/build.py: transcript
scoring, tokens_match); this file only adds what Stella's note on build.py score asked for: a mandatory wall
(sprint-bench scoring/candidate_wall.py via wallrun.py on the bench) and a refused empty ledger.

The trusted parent is this process, on the coordinator. It exports the card's pinned BASE from its own clone, copies ONE
file (the card's PATHS module) from the candidate, writes the requests with every reply replaced by "?", ships
that tree to the bench, runs the BASE's own gate in transcript mode inside the wall, and compares the replies
here. Expected replies never leave the coordinator. `prove` ships the reference and the mutant module to the bench, each
inside one walled run that is removed when it ends; `score` ships neither.

  portscore.py prove LIB LANG UNIT --host H        base red, reference green, mutant red (public and referee)
  portscore.py score LIB LANG UNIT --host H --candidate FILE
Prints one JSON object. Verdict words: green, red (a completed transcript with a witnessed mismatch), hold
(anything incomplete: build failure, crash, missing replies, wall error), timeout (the grading run hit its guard).
"""
import argparse, importlib.util, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CORPUS = ROOT / "sprint-card-corpus"
REFEREE = Path(os.environ.get("BC_REFEREE", ROOT.parent / "port-cards" / "schema-referee"))
GRADE_TIMEOUT = 3600  # a guard on one grading run, reported as timeout, never as red
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ForwardAgent=no", "-o", "ServerAliveInterval=30"]


def lib(name):
    """Load the port tool for one library. Every library is run by ports/reliable/build.py with PORT_LIBRARY_DIR
    naming its directory; ports/fixed/build.py is only a command-line shim that re-runs that file as __main__
    (importing it would run its argument parser against this program's arguments, the 2026-12-04 fault)."""
    os.environ["PORT_LIBRARY_DIR"] = str(CORPUS / "ports" / name)
    spec = importlib.util.spec_from_file_location(f"build_{name}", CORPUS / "ports" / "reliable" / "build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if m.LIBRARY != name:
        raise SystemExit(f"port tool loaded {m.LIBRARY}, wanted {name}")
    return m


def walled(tree, gate, host, label):
    """Run gate in tree inside the wall on host. Returns (kind, status, lines, seconds)."""
    remote = f"/var/tmp/bc-score/{label}"
    tar = subprocess.run(["tar", "--no-xattrs", "-C", str(tree), "-cf", "-", "."], capture_output=True, check=True,
                         env=dict(os.environ, COPYFILE_DISABLE="1")).stdout
    script = (f"rm -rf {remote} && mkdir -p {remote} && tar -x -C {remote} && "
              f"bash -lc 'python3 -I ~/bc-trial/wallrun.py ~/bc-trial/sprint-bench {remote} {GRADE_TIMEOUT} -- {gate}'; "
              f"rm -rf {remote}")
    t0 = time.time()
    r = subprocess.run(SSH + [host, script], input=tar, capture_output=True)
    secs = round(time.time() - t0, 1)
    lines = [l for l in r.stdout.decode(errors="replace").splitlines() if l.strip()]
    if not lines:
        return "hold", None, [f"no trailer from the bench (ssh exit {r.returncode}): {r.stderr.decode(errors='replace')[-200:]}"], secs
    trailer = lines.pop()
    if trailer == "BC-TIMEOUT":
        return "timeout", None, lines, secs
    if trailer.startswith("BC-WALL-ERROR="):
        return "hold", None, [trailer], secs
    if not trailer.startswith("BC-EXIT="):
        return "hold", None, [f"no trailer: {trailer[:160]}"], secs
    return "ran", int(trailer[8:]), lines, secs


def transcript(B, tree, gate, unit, vec_path, host, label):
    cases = []
    for number, line in enumerate(Path(vec_path).read_text().splitlines(), 1):
        if line and not line.startswith("#"):
            req, want = line.split(" => ", 1)
            cases.append((number, req, want))
    if not cases:
        return {"kind": "hold", "why": "empty ledger refused", "cases": 0}
    (Path(tree) / "inputs.vec").write_text("".join(f"{req} => ?\n" for _, req, _ in cases))
    cmd = "env PORT_TRANSCRIPT=1 " + gate.replace(f"vectors/{unit}.vec", "inputs.vec")
    kind, status, lines, secs = walled(tree, cmd, host, label)
    (Path(tree) / "inputs.vec").unlink()
    out = {"cases": len(cases), "seconds": secs}
    if kind == "timeout":
        return dict(out, kind="timeout", why=f"grading run reached its {GRADE_TIMEOUT} s guard")
    if kind == "hold":
        return dict(out, kind="hold", why=lines[-1][:300])
    if status in B.HOLD_STATUSES:
        return dict(out, kind="hold", status=status, why=B.HOLD_STATUSES[status] + ": " + " / ".join(lines[-4:])[:400])
    got = [l[4:] if l.startswith("GOT ") else "" for l in lines if l == "GOT" or l.startswith("GOT ")]
    m = B.TRANSCRIPT_RE.match(lines[-1]) if lines else None
    if status != 0 or not m or m.group(1) != unit or int(m.group(2)) != len(cases) or len(got) != len(cases):
        return dict(out, kind="hold", why=f"incomplete transcript (exit {status}, {len(got)} of {len(cases)} replies): "
                                         + " / ".join(lines[-3:])[:400])
    bad = [(n, r, w, g) for (n, r, w), g in zip(cases, got) if not B.tokens_match(g, w)]
    if not bad:
        return dict(out, kind="green", why=f"{len(cases)} of {len(cases)} replies match")
    n, r, w, g = bad[0]
    return dict(out, kind="red", why=f"{len(bad)} of {len(cases)} replies differ",
                witness=f"line {n}: {r[:160]} | want: {w[:120]} | got: {g[:120]}")


def export_base(B, lang, unit, tree):
    base = B.read_bases()[(lang, unit)]
    arch = subprocess.run(["git", "-C", str(B.REPO), "archive", base], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(tree)], input=arch, check=True)
    return base


def both(B, tree, lang, unit, host, label):
    gate = B.fmt(B.lang_conf(lang)["gate"], unit)
    pub = transcript(B, tree, gate, unit, Path(tree) / "vectors" / f"{unit}.vec", host, label + "-p")
    ref = transcript(B, tree, gate, unit, REFEREE / "ports" / B.LIBRARY / "vectors" / f"{unit}.vec", host, label + "-r")
    return pub, ref


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prove", "score"]); ap.add_argument("lib"); ap.add_argument("lang"); ap.add_argument("unit")
    ap.add_argument("--host", required=True); ap.add_argument("--candidate")
    a = ap.parse_args()
    B = lib(a.lib)
    conf = B.lang_conf(a.lang)
    mod = conf["modules"][a.unit]
    label = f"{a.lib}-{a.lang}-{a.unit}-{os.getpid()}"
    card = CORPUS / "ports" / a.lib / "cards" / a.lang / f"{a.unit}.md"
    out = {"card": f"port/{a.lib}/{a.lang}/{a.unit}", "host": a.host, "brief_sha256": B.brief_digest(card), "paths": mod}
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "t"; tree.mkdir()
        out["base"] = export_base(B, a.lang, a.unit, tree)
        if a.cmd == "score":
            cand = Path(a.candidate)
            if cand.is_symlink() or not cand.is_file():
                out.update(verdict="hold", cause="no submission file at the card's PATHS")
                print(json.dumps(out)); return 0
            if cand.read_bytes() == (tree / mod).read_bytes():
                out["unchanged_from_base"] = True
            shutil.copyfile(cand, tree / mod)
            pub, ref = both(B, tree, a.lang, a.unit, a.host, label)
            out.update(public=pub, referee=ref)
            kinds = (pub["kind"], ref["kind"])
            if "timeout" in kinds: v, c = "timeout", "grading guard"
            elif "hold" in kinds: v, c = "hold", (pub if pub["kind"] == "hold" else ref)["why"]
            elif kinds == ("green", "green"): v, c = "pass", ""
            else:
                w = ref if ref["kind"] == "red" else pub
                v, c = "fail", ("referee: " if w is ref else "public: ") + w["why"] + " | " + w.get("witness", "")
            out.update(verdict=v, cause=c)
        else:
            ref_src = REFEREE / "ports" / B.LIBRARY / "ref" / a.lang / Path(mod).name
            out["base_public"], out["base_referee"] = both(B, tree, a.lang, a.unit, a.host, label + "-b")
            shutil.copy(ref_src, tree / mod)
            out["ref_public"], out["ref_referee"] = both(B, tree, a.lang, a.unit, a.host, label + "-g")
            out["mutant"] = B.apply_mutant(tree, a.lang, a.unit, str(REFEREE))
            _, out["mutant_referee"] = both(B, tree, a.lang, a.unit, a.host, label + "-m")
            want = {"base_public": "red", "base_referee": "red", "ref_public": "green", "ref_referee": "green", "mutant_referee": "red"}
            bad = [f"{k}: {out[k]['kind']} ({out[k]['why'][:200]})" for k, v in want.items() if out[k]["kind"] != v]
            out["proved"] = not bad
            out["not_proved_because"] = bad
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
