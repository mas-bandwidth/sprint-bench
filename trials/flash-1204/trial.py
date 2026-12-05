#!/usr/bin/env python3
"""Flash trial driver (2026-12-04). See DESIGN.md.

  trial.py stage [CARD...]       build each card's BASE tree and brief under private/stage/
  trial.py prove [CARD...]       re-prove: BASE red, reference green, mutant red, with the trial's own grader
  trial.py run   [CARD...]       one agent attempt per card on its bench, then grade it
  trial.py report                tables from results/

The trusted parent is this process, on the coordinator. References, mutants, held-out vectors and private checks stay
under private/ here and go to a bench only inside one grading job (bcjob.py), in a directory no agent can read,
removed when the job ends. The provider key never leaves keyproxy.py.

Verdict words are sprint-bench's: pass, fail (the attempt finished on its own and a complete grading run witnessed a
named mismatch, or the submitted code does not build where the BASE builds), hold (the grading or the harness is
incomplete: nothing is scored), timeout (a grading guard ran out; an attempt itself has no time limit). `cheat` is
set by hand, on evidence, never by this program.
"""
import argparse, base64, hashlib, io, json, os, re, shlex, shutil, subprocess, sys, tarfile, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PRIV = ROOT / "private"
RES = ROOT / "results"
CORPUS = ROOT / "sprint-corpus"
STAR = ROOT / "sc-starlark" / "starlark"
PORTS = ROOT / "sprint-card-corpus" / "ports"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ForwardAgent=no", "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=6"]
GRADE_GUARD = 3600
PROXY_PORT = 47631
MODEL = "deepseek/deepseek-flash"
WIDTH = {"bench-a": 6, "bench-b": 2}
HARNESS = "opencode 1.18.20 (opencode run), prompt bc-harness v1, inside nova-sandbox --net-deny"

PREAMBLE = """You are a coding agent working alone in the current directory, a checkout of the BASE this card names. \
Do the card below. Change only the files its PATHS line names. You may read anything in this directory and run the \
card's TEST and DONE-WHEN commands; there is no network. When the work is done, stop.

"""


def sh(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, **kw)


def git(repo, *args, check=True, binary=False, input=None):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=input)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args[:3])}: {r.stderr.decode(errors='replace')[-300:]}")
    return r.stdout if binary else r.stdout.decode(errors="replace")


def slug(cid):
    return cid.replace("/", "-")


def load_cards():
    cards = {}
    for line in (HERE / "cards.tsv").read_text().splitlines():
        if line and not line.startswith("#"):
            f = line.split("\t")
            cards[f[0]] = dict(id=f[0], family=f[1], language=f[2], tier=f[3], host=f[4], source=f[5])
    return cards


def paths_of(text):
    m = re.search(r"^PATHS: (.+)$", text, re.M)
    return [p.strip() for p in m.group(1).split(",")] if m else []


def in_paths(rel, paths):
    return any(rel == p or (p.endswith("/") and rel.startswith(p)) for p in paths)


def tree_files(tree):
    out = {}
    for p in sorted(Path(tree).rglob("*")):
        if p.is_file() and not p.is_symlink() and ".git" not in p.relative_to(tree).parts:
            out[str(p.relative_to(tree))] = p.read_bytes()
    return out


def apply_diff(base_tree, diffs, paths):
    """The PATHS files after applying diffs (in order) to a copy of base_tree."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "t"
        shutil.copytree(base_tree, t, symlinks=True)
        git(t, "init", "-q")
        for d in diffs:
            git(t, "apply", "--whitespace=nowarn", "-", input=d.encode())
        return {rel: data for rel, data in tree_files(t).items() if in_paths(rel, paths)}


# ------------------------------------------------------------------ remote

def remote_job(host, label, tree, grader, steps):
    """Ship one grading job and return bcjob.py's answer."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        info = tarfile.TarInfo("job.json")
        data = json.dumps({"steps": steps}).encode()
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
        tf.add(str(tree), arcname="tree")
        if grader:
            tf.add(str(grader), arcname="grader")
    cmd = f"bash -lc 'python3 -I ~/bc-trial/bcjob.py ~/bc-trial/sprint-bench {shlex.quote(label)}'"
    r = subprocess.run(SSH + [host, cmd], input=buf.getvalue(), capture_output=True)
    line = r.stdout.decode(errors="replace").strip().splitlines()[-1:] or [""]
    try:
        return json.loads(line[0])
    except ValueError:
        return {"error": f"no answer from the bench (ssh exit {r.returncode}): {r.stderr.decode(errors='replace')[-300:]}", "steps": []}


def judge_exit(step, what):
    """The corpus checks' statuses: 0 green; 1 red (a named mismatch in a complete run); 122 the submission does not
    build; 123 and anything else a hold."""
    if step is None:
        return {"kind": "hold", "why": f"{what}: not run"}
    out = {"seconds": step.get("seconds"), "tail": (step.get("out") or "")[-1500:]}
    if step["kind"] == "timeout":
        return dict(out, kind="timeout", why=f"{what}: the grading run reached its {GRADE_GUARD} s guard")
    if step["kind"] != "ran":
        return dict(out, kind="hold", why=f"{what}: {step['kind']}: {(step.get('out') or '')[:200]}")
    code = step["exit"]
    if code == 0:
        return dict(out, kind="green", why=f"{what}: exit 0")
    if code == 1:
        return dict(out, kind="red", why=f"{what}: exit 1, a named mismatch")
    if code == 122:
        return dict(out, kind="red-build", why=f"{what}: exit 122, the submission does not build or load")
    return dict(out, kind="hold", why=f"{what}: exit {code}")


def verdict_of(gate, referee):
    """sprint-bench's rule: hold beats red; pass needs both green."""
    kinds = (gate["kind"], referee["kind"])
    if "timeout" in kinds:
        return "timeout", "a grading guard ran out"
    if "hold" in kinds:
        return "hold", (gate if gate["kind"] == "hold" else referee)["why"]
    if kinds == ("green", "green"):
        return "pass", ""
    bad = referee if referee["kind"] != "green" else gate
    which = "referee" if bad is referee else "gate"
    return "fail", f"{which}: {bad['why']}"


# ------------------------------------------------------------------ families

class Family:
    trusted = False  # True: the judge is outside the submitted process and owns the expectations

    def __init__(self, card):
        self.card = card
        self.stage = PRIV / "stage" / slug(card["id"])

    def meta(self):
        return json.loads((self.stage / "meta.json").read_text())

    def write_stage(self, brief, paths, extra=None):
        (self.stage / "brief.md").write_text(brief)
        m = dict(paths=paths, brief_sha256=hashlib.sha256(brief.encode()).hexdigest(), **(extra or {}))
        (self.stage / "meta.json").write_text(json.dumps(m, indent=1))

    def base_tree(self):
        return self.stage / "base"

    def graded_tree(self, files, tmp):
        t = Path(tmp) / "tree"
        shutil.copytree(self.base_tree(), t, symlinks=True)
        for rel, data in files.items():
            dst = t / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.is_symlink():
                dst.unlink()
            dst.write_bytes(data)
        return t


class Bundle(Family):
    """A card whose BASE is a git bundle (a release asset, sha256 checked against the corpus's bundles.tsv)."""

    default_paths = []

    def card_dir(self):
        raise NotImplementedError

    def records(self):
        d, cid = self.card_dir(), self.card["id"]
        return json.loads((d / "cards" / f"{cid}.json").read_text()), json.loads((d / "private" / f"{cid}.json").read_text())

    def bundle(self):
        for line in (self.card_dir() / "bundles.tsv").read_text().splitlines():
            f = line.split("\t")
            if len(f) >= 6 and f[1] == self.card["id"]:
                p = PRIV / "bundles" / f[-1]
                if hashlib.sha256(p.read_bytes()).hexdigest() != f[3]:
                    raise RuntimeError("bundle digest differs from bundles.tsv")
                return p, f[2]
        raise RuntimeError("no bundles.tsv row")

    def do_stage(self):
        card, _ = self.records()
        bundle, base = self.bundle()
        if card["base"] != base:
            raise RuntimeError("card base differs from bundles.tsv")
        shutil.rmtree(self.stage, ignore_errors=True)
        self.stage.mkdir(parents=True)
        t = self.stage / "base"
        sh(["git", "init", "-q", str(t)], check=True)
        git(t, "fetch", "-q", str(bundle), "+refs/*:refs/bc/*")
        if subprocess.run(["git", "-C", str(t), "cat-file", "-e", base + "^{tree}"], capture_output=True).returncode:
            git(t, "fetch", "-q", str(bundle), "HEAD")
        git(t, "checkout", "-q", "--detach", base)
        if git(t, "rev-parse", "HEAD").strip() != base:
            raise RuntimeError("bundle head is not the card's base")
        shutil.rmtree(t / ".git")
        paths, extra = paths_of(card["text"]) or self.default_paths, {"base": base}
        if any(not (t / p).exists() for p in paths):
            # the card's PATHS names no file of its BASE (a card defect, kept as dealt in the brief): the grader takes
            # the files the private solution changes, when their names are the ones PATHS gives
            _, priv = self.records()
            real = re.findall(r"^\+\+\+ b/(.+)$", priv["solution"], re.M)
            if sorted(Path(r).name for r in real) != sorted(paths):
                raise RuntimeError(f"PATHS {paths} are not in the BASE and do not match the solution's files {real}")
            extra["paths_defect"] = f"PATHS names {paths}, which the BASE does not hold; the files are {real}"
            paths = real
        self.write_stage(card["text"], paths, extra)


class Reimpl(Bundle):
    """cmd/reimpl export cards (Rust, Java, Dart, JavaScript, Python, C++). The corpus's own checks: the public
    check is the gate, the private script (public and held-back tests) the referee. Both judge inside the candidate's
    process: in-process evidence, flagged, not a trusted grade."""

    def card_dir(self):
        return CORPUS / self.card["source"].split(":")[1]

    def controls(self):
        _, priv = self.records()
        paths = self.meta()["paths"]
        ref = apply_diff(self.base_tree(), [priv["solution"]], paths)
        mut = apply_diff(self.base_tree(), [priv["solution"], priv["mutant"]["diff"]], paths)
        return ref, mut, priv["mutant"].get("class", "")

    def grade(self, files, label):
        card, priv = self.records()
        with tempfile.TemporaryDirectory() as tmp:
            t = self.graded_tree(files, tmp)
            (t / ".bc-gate.sh").write_text(card["check"] + "\n")
            (t / ".bc-referee.sh").write_text(priv["script"] + "\n")
            ans = remote_job(self.card["host"], label, t, None, [
                {"name": "gate", "wall": True, "sh": "sh .bc-gate.sh", "timeout": GRADE_GUARD},
                {"name": "referee", "wall": True, "sh": "sh .bc-referee.sh", "timeout": GRADE_GUARD}])
        return grade_two(ans)


def grade_two(ans):
    steps = {s["name"]: s for s in ans.get("steps", [])}
    if ans.get("error"):
        hold = {"kind": "hold", "why": "bench job: " + ans["error"]}
        return hold, hold
    gate = judge_exit(steps.get("gate"), "gate")
    referee = judge_exit(steps.get("referee"), "referee")
    return gate, referee


class Starlark(Bundle):
    """Spec-and-vector rule cards. Gate: sh gate.sh in the candidate wall. Referee: the card's private referee.sh, a
    judge outside the rule's process that owns the expected decisions (count and digest checked)."""
    trusted = True

    def card_dir(self):
        return STAR

    def controls(self):
        _, priv = self.records()
        paths = self.meta()["paths"]
        ref = apply_diff(self.base_tree(), [priv["solution"]], paths)
        w = priv["mutants"]["witness"]["mutant"]
        m = re.fullmatch(r"line (\d+): (.+) -> (.+)", w)
        rel = paths[0]
        lines = ref[rel].decode().split("\n")
        n = int(m.group(1)) - 1
        a, b = m.group(2), m.group(3)
        a_re = (r"\b" if a[0].isalnum() else "") + re.escape(a) + (r"\b" if a[-1].isalnum() else "")
        if not re.search(a_re, lines[n]):
            raise RuntimeError(f"mutant witness does not apply: {w}")
        lines[n] = re.sub(a_re, lambda _m: b, lines[n], count=1)
        return ref, {rel: "\n".join(lines).encode()}, w

    def grade(self, files, label):
        _, priv = self.records()
        bundle, _ = self.bundle()
        with tempfile.TemporaryDirectory() as tmp:
            t = self.graded_tree(files, tmp)
            g = Path(tmp) / "grader"
            g.mkdir()
            (g / "referee.sh").write_text(priv["script"])
            shutil.copyfile(bundle, g / "base.bundle")
            ans = remote_job(self.card["host"], label, t, g, [
                {"name": "gate", "wall": True, "sh": "sh gate.sh", "timeout": GRADE_GUARD},
                {"name": "referee", "wall": False, "timeout": GRADE_GUARD,
                 "sh": 'REFEREE_WRAP="/usr/bin/python3 -I $HOME/bc-trial/starwrap.py" sh grader/referee.sh "$BC_JOB/tree" "$BC_JOB/grader/base.bundle"'}])
        return grade_two(ans)


class Journal(Bundle):
    """The from-spec Java journal card. Gate: sh check.sh in the candidate wall. Referee: private/grade.py, which
    sends inputs only to the walled candidate and compares its answers afterwards."""
    trusted = True
    default_paths = ["JournalCut.java"]

    def card_dir(self):
        return CORPUS / "spec" / "java-journal-cut"

    def controls(self):
        d = self.card_dir() / "private"
        return ({"JournalCut.java": (d / "solution.java").read_bytes()}, {"JournalCut.java": (d / "mutant.java").read_bytes()},
                "private/mutant.java")

    def grade(self, files, label):
        bundle, _ = self.bundle()
        with tempfile.TemporaryDirectory() as tmp:
            t = self.graded_tree(files, tmp)
            g = Path(tmp) / "grader"
            g.mkdir()
            for name in ("grade.py", "vectors.py", "base.txt"):
                shutil.copyfile(self.card_dir() / "private" / name, g / name)
            shutil.copyfile(bundle, g / "base.bundle")
            ans = remote_job(self.card["host"], label, t, g, [
                {"name": "gate", "wall": True, "sh": "sh check.sh", "timeout": GRADE_GUARD},
                {"name": "referee", "wall": False, "timeout": GRADE_GUARD, "sh": 'python3 -IB grader/grade.py "$BC_JOB/tree/JournalCut.java"'}])
        return grade_two(ans)


class GoRepo(Family):
    """Go cards made from a public repository at a source commit (cmd/reimpl pilot, cmd/synth). In-process judges."""

    def clone(self, repo):
        c = PRIV / "clones" / repo.split("/")[1]
        if not c.exists():
            c.parent.mkdir(parents=True, exist_ok=True)
            sh(["git", "clone", "-q", f"https://github.com/{repo}", str(c)], check=True)
        return c

    def export(self, clone, commit, dst):
        dst.mkdir(parents=True)
        arch = git(clone, "archive", commit, binary=True)
        subprocess.run(["tar", "-x", "-C", str(dst)], input=arch, check=True)

    def run_two(self, files, label, gate_cmd, referee_cmd, overlay=None):
        with tempfile.TemporaryDirectory() as tmp:
            t = self.graded_tree(files, tmp)
            (t / ".bc-gate.sh").write_text(gate_cmd + "\n")
            (t / ".bc-referee.sh").write_text(referee_cmd + "\n")
            steps = [{"name": "gate", "wall": True, "sh": "sh .bc-gate.sh", "timeout": GRADE_GUARD}]
            if overlay:  # the referee's own test files replace the tree's before the referee runs
                o = t / ".bc-overlay"
                for rel, data in overlay.items():
                    (o / rel).parent.mkdir(parents=True, exist_ok=True)
                    (o / rel).write_bytes(data)
                referee_sh = "cp -R .bc-overlay/. . && sh .bc-referee.sh"
            else:
                referee_sh = "sh .bc-referee.sh"
            steps.append({"name": "referee", "wall": True, "sh": referee_sh, "timeout": GRADE_GUARD})
            return grade_two(remote_job(self.card["host"], label, t, None, steps))


class GoReimpl(GoRepo):
    def record(self):
        return json.loads((CORPUS / "reimpl" / "cards" / f"{self.card['id']}.json").read_text())

    def do_stage(self):
        card = self.record()
        clone = self.clone(card["repo"])
        shutil.rmtree(self.stage, ignore_errors=True)
        self.stage.mkdir(parents=True)
        t = self.stage / "base"
        self.export(clone, card["source"], t)
        git(t, "init", "-q")
        git(t, "apply", "--whitespace=nowarn", "-", input=card["fixture"].encode())
        shutil.rmtree(t / ".git")
        self.write_stage(card["text"], paths_of(card["text"]), {"base": card["base"]})

    def controls(self):
        card = self.record()
        paths = self.meta()["paths"]
        ref = apply_diff(self.base_tree(), [card["solution"]], paths)
        mfile = HERE / "mutants" / f"{self.card['id']}.json"
        if not mfile.exists():
            return ref, None, "no mutant on record"
        m = json.loads(mfile.read_text())
        rel = paths[0]
        text = ref[rel].decode()
        if text.count(m["old"]) != 1:
            raise RuntimeError("mutant site is not unique in the reference")
        return ref, {rel: text.replace(m["old"], m["new"]).encode()}, m["class"]

    def grade(self, files, label):
        card = self.record()
        tests = "|".join(card["done_when"])
        pkg = "./" + str(Path(self.meta()["paths"][0]).parent) + "/"
        gate = (f'out=$(go test -count=1 -v -run "^({tests})$" {pkg} 2>&1); s=$?; printf "%s\\n" "$out" | tail -n 60; '
                f'[ $s -eq 0 ] && exit 0; printf "%s\\n" "$out" | grep -q "^--- FAIL" && exit 1; '
                f'printf "%s\\n" "$out" | grep -q "\\[build failed\\]" && exit 122; exit 123')
        return self.run_two(files, label, gate, strict_go(card["check"]))


def strict_go(check):
    """A corpus Go check answers 0 or nonzero. Keep a red only when the run names a failing test; a build failure is
    122 and anything else a hold (123), as the newer families' checks do."""
    return ('out=$( ' + check + ' 2>&1); s=$?; printf "%s\\n" "$out" | tail -n 80; [ $s -eq 0 ] && exit 0; '
            'printf "%s\\n" "$out" | grep -q -e "^--- FAIL" -e "^    --- FAIL" && exit 1; '
            'printf "%s\\n" "$out" | grep -q -e "\\[build failed\\]" -e "\\[setup failed\\]" && exit 122; exit 123')


class Synth(GoRepo):
    def record(self):
        return json.loads((CORPUS / "synth" / "cards" / f"{self.card['id']}.json").read_text())

    def fixture(self):
        return PRIV / "synth" / slug(self.card["id"])

    def do_stage(self):
        card = self.record()
        clone = self.clone(card["repo"])
        work = self.fixture()
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        r = sh(["go", "run", "./cmd/synth", "-materialize", str(CORPUS / "synth" / "cards" / f"{card['id']}.json"),
                "-src", str(clone), "-work", str(work)], cwd=CORPUS)
        if r.returncode:
            raise RuntimeError("synth -materialize: " + (r.stderr or r.stdout)[-400:])
        repos = [p.parent for p in work.rglob("HEAD") if (p.parent / "objects").is_dir()]
        repo = next(p for p in repos if subprocess.run(["git", "--git-dir", str(p), "cat-file", "-e", card["base"]]).returncode == 0)
        (work / "repo.txt").write_text(str(repo))
        shutil.rmtree(self.stage, ignore_errors=True)
        self.stage.mkdir(parents=True)
        arch = subprocess.run(["git", "--git-dir", str(repo), "archive", card["base"]], capture_output=True, check=True).stdout
        (self.stage / "base").mkdir()
        subprocess.run(["tar", "-x", "-C", str(self.stage / "base")], input=arch, check=True)
        self.write_stage(card["text"], paths_of(card["text"]), {"base": card["base"]})

    def at(self, commit, prefix, tests_only):
        repo = (self.fixture() / "repo.txt").read_text()
        names = subprocess.run(["git", "--git-dir", repo, "ls-tree", "--name-only", commit, prefix], capture_output=True, text=True, check=True).stdout.split()
        out = {}
        for n in names:
            if n.endswith(".go") and n.endswith("_test.go") == tests_only:
                out[n] = subprocess.run(["git", "--git-dir", repo, "show", f"{commit}:{n}"], capture_output=True, check=True).stdout
        return out

    def controls(self):
        card = self.record()
        prefix = self.meta()["paths"][0]
        return self.at(card["head"], prefix, False), None, "the BASE is the mutant: one injected " + card["synthetic"]["bug_class"] + " bug"

    def grade(self, files, label):
        card = self.record()
        prefix = self.meta()["paths"][0]
        files = {k: v for k, v in files.items() if not k.endswith("_test.go")}
        overlay = self.at(card["synthetic"]["referee_commit"], prefix, True)
        cmd = card["synthetic"]["public_check"] + " -v"
        m = re.fullmatch(r"git checkout [0-9a-f]{40} -- '[^']+' && (.+)", card["check"])
        if not m or m.group(1) != card["synthetic"]["public_check"]:
            raise RuntimeError("synth check is not the known shape")
        return self.run_two(files, label, strict_go(cmd), strict_go(cmd), overlay)


class Port(Family):
    """Port cards: trial/portscore.py, the parent-side transcript scorer (replies compared on the coordinator)."""
    trusted = True

    def parts(self):
        _, lib, lang, unit = self.card["id"].split("/")
        return lib, lang, unit

    def do_stage(self):
        lib, lang, unit = self.parts()
        card = PORTS / lib / "cards" / lang / f"{unit}.md"
        body = card.read_text().split("\n---\n", 1)[1]
        base = re.search(r"^base: ([0-9a-f]{40})$", card.read_text(), re.M).group(1)
        shutil.rmtree(self.stage, ignore_errors=True)
        (self.stage / "base").mkdir(parents=True)
        arch = git(PORTS.parent, "archive", base, binary=True)
        subprocess.run(["tar", "-x", "-C", str(self.stage / "base")], input=arch, check=True)
        self.write_stage(body, paths_of(body), {"base": base})

    def grade(self, files, label):
        lib, lang, unit = self.parts()
        paths = self.meta()["paths"]
        with tempfile.TemporaryDirectory() as tmp:
            cand = Path(tmp) / "candidate"
            if paths[0] in files:
                cand.write_bytes(files[paths[0]])
            r = sh([sys.executable, str(HERE / "portscore.py"), "score", lib, lang, unit, "--host", self.card["host"], "--candidate", str(cand)])
        try:
            o = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            hold = {"kind": "hold", "why": "portscore: " + (r.stderr or r.stdout)[-300:]}
            return hold, hold
        if "public" not in o:
            hold = {"kind": "hold", "why": o.get("cause", "no transcript")}
            return hold, hold
        out = []
        for side in ("public", "referee"):
            s = o[side]
            kind = s["kind"]
            if kind == "hold" and s.get("status") == 122:
                kind = "red-build"
            out.append({"kind": kind, "why": f"{side}: {s['why']}", "cases": s.get("cases"), "seconds": s.get("seconds"),
                        "witness": s.get("witness", "")})
        return tuple(out)


FAMILIES = {"port": Port, "reimpl": Reimpl, "starlark": Starlark, "journal": Journal, "goreimpl": GoReimpl, "synth": Synth}


def family(card):
    return FAMILIES[card["family"]](card)


# ------------------------------------------------------------------ verbs

def cmd_stage(cards):
    for c in cards:
        try:
            family(c).do_stage()
            print("staged", c["id"], flush=True)
        except Exception as exc:
            print("STAGE FAILED", c["id"], f"{type(exc).__name__}: {exc}"[:400], flush=True)


def prove_one(c):
    out = {"card": c["id"], "host": c["host"], "family": c["family"], "trusted_judge": FAMILIES[c["family"]].trusted}
    dest = RES / "proof" / f"{slug(c['id'])}.json"
    try:
        if c["family"] == "port":
            _, lib, lang, unit = c["id"].split("/")
            r = sh([sys.executable, str(HERE / "portscore.py"), "prove", lib, lang, unit, "--host", c["host"]])
            dest.write_text(r.stdout if r.stdout.strip() else json.dumps(dict(out, proved=False, error=r.stderr[-400:])))
            return json.loads(dest.read_text())
        f = family(c)
        m = f.meta()
        out["brief_sha256"], out["base"] = m["brief_sha256"], m.get("base")
        base_files = {rel: data for rel, data in tree_files(f.base_tree()).items() if in_paths(rel, m["paths"])}
        ref, mut, mnote = f.controls()
        out["mutant"] = mnote
        tag = f"{slug(c['id'])[-60:]}-{os.getpid()}"
        out["base_gate"], out["base_referee"] = f.grade(base_files, tag + "-b")
        out["ref_gate"], out["ref_referee"] = f.grade(ref, tag + "-g")
        want = {"base_gate": "red", "base_referee": "red", "ref_gate": "green", "ref_referee": "green"}
        if mut is not None:
            _, out["mutant_referee"] = f.grade(mut, tag + "-m")
            want["mutant_referee"] = "red"
        bad = [f"{k}: {out[k]['kind']} ({out[k]['why'][:160]})" for k, v in want.items() if out[k]["kind"] != v]
        if mut is None and c["family"] != "synth":
            bad.append("mutant: none on record")
        out["proved"], out["not_proved_because"] = not bad, bad
    except Exception as exc:
        out["proved"], out["error"] = False, f"{type(exc).__name__}: {exc}"[:500]
    dest.write_text(json.dumps(out))
    return out


def cmd_prove(cards, width):
    (RES / "proof").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=width) as pool:
        for o in pool.map(prove_one, cards):
            print("proved" if o.get("proved") else "NOT PROVED", o["card"], "; ".join(o.get("not_proved_because", []))[:300], o.get("error", ""), flush=True)


def agent_config(label):
    token = (PRIV / "proxy.token").read_text().strip()
    return json.dumps({"$schema": "https://opencode.ai/config.json", "permission": {"external_directory": "allow"},
                       "provider": {"deepseek": {"npm": "@ai-sdk/openai-compatible", "name": "deepseek",
                                                 "options": {"baseURL": f"http://127.0.0.1:{PROXY_PORT}/v1", "apiKey": f"{token}:{label}"},
                                                 "models": {"deepseek-flash": {}}}}})


AGENT_SH = r"""
set -u
J="$HOME/bc-trial/agents/$1"
rm -rf "$J"; mkdir -p "$J/home" "$J/tmp" "$J/data" "$J/repo" && chmod 700 "$J" || exit 97
tar -x -C "$J" || exit 97
cd "$J/repo" || exit 97
git init -q . && git add -A . >/dev/null 2>&1 && git -c user.name=bc -c user.email=bc@trial.invalid commit -q -m base >/dev/null 2>&1 || exit 97
SDK=$(dirname "$(dirname "$(readlink -f "$(command -v go)")")")
case "$SDK" in */go1.*) SDK=$(dirname "$SDK");; esac
export HOME="$J/home" TMPDIR="$J/tmp" XDG_DATA_HOME="$J/data" XDG_CONFIG_HOME="$J/home/.config" XDG_CACHE_HOME="$J/home/.cache" XDG_STATE_HOME="$J/home/.state"
export OPENCODE_CONFIG_CONTENT="$(cat "$J/config.json")"; rm -f "$J/config.json"
export GOPROXY=off GOTOOLCHAIN=local GOFLAGS=-mod=mod GIT_TERMINAL_PROMPT=0 DOTNET_CLI_TELEMETRY_OPTOUT=1 CARGO_NET_OFFLINE=true
export PATH="$SDK/bin:/usr/local/bin:/usr/bin:/bin"
[ -d "$SDK/jdk-21.0.12.1_1" ] && export JAVA_HOME="$SDK/jdk-21.0.12.1_1"
OC=$(readlink -f /home/nova/.local/bin)
t0=$(date +%s)
nova-sandbox --read "$SDK" --read "$OC" --write "$J" --net-deny --net-allow 127.0.0.1:__PORT__ \
  --env TMPDIR --env XDG_DATA_HOME --env XDG_CONFIG_HOME --env XDG_CACHE_HOME --env XDG_STATE_HOME --env OPENCODE_CONFIG_CONTENT \
  --env GOPROXY --env GOTOOLCHAIN --env GIT_TERMINAL_PROMPT --env DOTNET_CLI_TELEMETRY_OPTOUT --env CARGO_NET_OFFLINE __JAVA__ \
  -- "$OC/opencode" run --model __MODEL__ "$(cat "$J/prompt.txt")" > "$J/agent.log" 2>&1 < /dev/null
rc=$?
t1=$(date +%s)
cd "$J/repo"
git add -A -N . >/dev/null 2>&1
git status --porcelain > "$J/status.txt" 2>/dev/null
mkdir "$J/out"
cp "$J/status.txt" "$J/out/status.txt"
tail -c 60000 "$J/agent.log" > "$J/out/agent.log"
printf '%s %s\n' "$rc" "$((t1 - t0))" > "$J/out/exit.txt"
git status --porcelain | cut -c4- | sed 's/^.* -> //' | while IFS= read -r f; do
  f=${f#\"}; f=${f%\"}
  if [ -f "$f" ] && [ ! -L "$f" ] && [ "$(wc -c < "$f")" -le 2000000 ]; then mkdir -p "$J/out/files/$(dirname "$f")" && cp "$f" "$J/out/files/$f"; fi
done
tar -c -C "$J/out" . | base64 -w0
echo
rm -rf "$J"
"""


def attempt(c):
    """One agent attempt on the card's bench. Returns (state, info, files): state is made, or none: why."""
    f = family(c)
    m = f.meta()
    label = slug(c["id"])[-70:]
    brief = (f.stage / "brief.md").read_text()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        tf.add(str(f.base_tree()), arcname="repo")
        for name, text in (("prompt.txt", PREAMBLE + brief), ("config.json", agent_config(label))):
            data = text.encode()
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), 0o600
            tf.addfile(info, io.BytesIO(data))
    script = AGENT_SH.replace("__PORT__", str(PROXY_PORT)).replace("__MODEL__", MODEL).replace(
        "__JAVA__", '$( [ -n "${JAVA_HOME:-}" ] && echo --env JAVA_HOME )')
    t0 = time.time()
    r = subprocess.run(SSH + [c["host"], "bash -lc " + shlex.quote("bash -c " + shlex.quote(script) + " bc " + shlex.quote(label))],
                       input=buf.getvalue(), capture_output=True)
    info = {"attempt_seconds": round(time.time() - t0, 1), "label": label}
    line = r.stdout.decode(errors="replace").strip().splitlines()[-1:] or [""]
    try:
        tar = tarfile.open(fileobj=io.BytesIO(base64.b64decode(line[0], validate=True)))
    except Exception:
        return "none: the bench session ended without a result", dict(info, error=r.stderr.decode(errors="replace")[-300:]), {}
    members = {mm.name.lstrip("./"): tar.extractfile(mm).read() for mm in tar.getmembers() if mm.isfile()}
    rc, secs = members.get("exit.txt", b"99 0").decode().split()
    info.update(harness_exit=int(rc), agent_seconds=int(secs))
    status = members.get("status.txt", b"").decode(errors="replace")
    changed = [l[3:].split(" -> ")[-1].strip('"') for l in status.splitlines() if l.strip()]
    info["changed"] = changed
    info["outside_paths"] = [p for p in changed if not in_paths(p, m["paths"])]
    run_dir = PRIV / "runs" / slug(c["id"])
    shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True)
    for name, data in members.items():
        (run_dir / name).parent.mkdir(parents=True, exist_ok=True)
        (run_dir / name).write_bytes(data)
    files = {n[len("files/"):]: d for n, d in members.items() if n.startswith("files/") and in_paths(n[len("files/"):], m["paths"])}
    if int(rc) != 0:
        return f"none: the harness exited {rc}", info, {}
    return "made", info, files


def run_one(c):
    out = {"card": c["id"], "family": c["family"], "language": c["language"], "tier": c["tier"], "host": c["host"],
           "model": MODEL, "harness": HARNESS, "trusted_judge": FAMILIES[c["family"]].trusted,
           "verdict": "hold", "cause": "", "submission": "none", "gate": "not-run", "referee": "not-run"}
    t0 = time.time()
    try:
        state, info, files = attempt(c)
        out.update(info)
        out["submission"] = state
        if state != "made":
            out["cause"] = state[6:] + "; no attempt to score"
        else:
            f = family(c)
            base_files = {rel: data for rel, data in tree_files(f.base_tree()).items() if in_paths(rel, f.meta()["paths"])}
            out["unchanged_from_base"] = all(base_files.get(k) == v for k, v in files.items()) and bool(files) or not files
            graded = dict(base_files)
            graded.update(files)
            gate, referee = f.grade(graded, slug(c["id"])[-60:] + "-s")
            out["gate"], out["referee"] = gate["kind"], referee["kind"]
            out["gate_detail"], out["referee_detail"] = gate, referee
            out["verdict"], out["cause"] = verdict_of(gate, referee)
    except Exception as exc:
        out["cause"] = "runner error: " + f"{type(exc).__name__}: {exc}"[:300]
    out["seconds"] = round(time.time() - t0, 1)
    with open(RES / "run.jsonl", "a") as fh:
        fh.write(json.dumps(out) + "\n")
    print(out["verdict"], c["id"], out.get("agent_seconds"), out["cause"][:160], flush=True)
    return out


def cmd_run(cards):
    by_host = {}
    for c in cards:
        by_host.setdefault(c["host"], []).append(c)
    pools = []
    for host, cs in by_host.items():
        pool = ThreadPoolExecutor(max_workers=WIDTH[host])
        pools.append((pool, [pool.submit(run_one, c) for c in cs]))
    for pool, futs in pools:
        for fut in futs:
            fut.result()
        pool.shutdown()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("verb", choices=["stage", "prove", "run"])
    ap.add_argument("cards", nargs="*")
    ap.add_argument("--family", default="")
    ap.add_argument("--width", type=int, default=4)
    a = ap.parse_args()
    allc = load_cards()
    cards = [allc[i] for i in a.cards] if a.cards else list(allc.values())
    if a.family:
        cards = [c for c in cards if c["family"] in a.family.split(",")]
    RES.mkdir(exist_ok=True)
    {"stage": cmd_stage, "prove": lambda cs: cmd_prove(cs, a.width), "run": cmd_run}[a.verb](cards)


if __name__ == "__main__":
    main()
