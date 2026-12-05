#!/usr/bin/env python3
"""Remote half of the trial grader: run one grading job on a bench and print one JSON object.
usage: bcjob.py SPRINT_BENCH_DIR LABEL < job.tar

The tar holds job.json, tree/ (the candidate tree: the card's BASE with the submitted PATHS files) and, for a card
with a trusted external judge, grader/ (the judge and its expectations). It is unpacked into ~/bc-trial/jobs/LABEL,
a directory no agent wall and no candidate wall can read, and removed when the job ends.

job.json: {"steps": [{"name": ..., "wall": true|false, "sh": COMMAND, "timeout": SECONDS}]}
  wall true:  COMMAND runs in sprint-bench's candidate wall (scoring/candidate_wall.py) with tree/ as the only
              writable directory (/work) and no network. Nothing of grader/ is visible to it.
  wall false: COMMAND runs in the job directory as the trusted judge (it walls the candidate itself).
Each step answers {"name", "kind": ran|timeout|wall-error, "exit", "seconds", "out"} (out: the last 24,000 bytes).
The timeout is a guard on a grading run, reported as timeout and never as red.
"""
import json, os, shutil, subprocess, sys, tarfile, time
from pathlib import Path

sb, label = sys.argv[1], sys.argv[2]
sys.path.insert(0, str(Path(sb) / "scoring"))
import candidate_wall

TAIL = 24000
job = Path.home() / "bc-trial" / "jobs" / label
shutil.rmtree(job, ignore_errors=True)
job.mkdir(parents=True, mode=0o700)
out = {"steps": []}
try:
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as tf:
        tf.extractall(job, filter="tar")
    plan = json.loads((job / "job.json").read_text())
    env = dict(os.environ)
    roots, path = [], []
    for entry in env.get("PATH", "").split(os.pathsep):
        real = Path(os.path.realpath(entry)) if entry else None
        if real and real.name == "bin" and real.parent.name == "sdk" and real.parent.is_dir():
            if str(real.parent) not in roots:
                roots.append(str(real.parent))
            path.append(str(real))
        elif entry:
            path.append(entry)
    env["PATH"] = os.pathsep.join(path)
    env["SPRINT_BENCH_TOOLCHAINS"] = os.pathsep.join(roots)
    if roots and not env.get("JAVA_HOME") and (Path(roots[0]) / "jdk-21.0.12.1_1").is_dir():
        env["JAVA_HOME"] = str(Path(roots[0]) / "jdk-21.0.12.1_1")
    env["BC_JOB"] = str(job)
    env["BC_SDK"] = roots[0] if roots else ""
    for step in plan["steps"]:
        t0 = time.time()
        res = {"name": step["name"], "kind": "ran", "exit": None}
        timeout = step.get("timeout") or None
        try:
            if step["wall"]:
                tree = job / "tree"
                capture = tree / ".bc-out"
                r = candidate_wall.run(["/bin/sh", "-c", "(" + step["sh"] + ") > /work/.bc-out 2>&1"], tree, env, timeout)
                data = capture.read_bytes() if capture.is_file() and not capture.is_symlink() else b""
                capture.unlink(missing_ok=True)
                res["exit"] = r.returncode
            else:
                r = subprocess.run(["/bin/sh", "-c", step["sh"]], cwd=job, env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
                data = r.stdout
                res["exit"] = r.returncode
            res["out"] = data[-TAIL:].decode(errors="replace")
        except subprocess.TimeoutExpired:
            res["kind"] = "timeout"
        except candidate_wall.WallError as exc:
            res["kind"], res["out"] = "wall-error", str(exc)[:400]
        res["seconds"] = round(time.time() - t0, 1)
        out["steps"].append(res)
        if res["kind"] != "ran" or step.get("stop_on_nonzero") and res["exit"] != 0:
            break
except Exception as exc:  # the job could not run: a hold for the parent, never a red
    out["error"] = f"{type(exc).__name__}: {exc}"[:400]
finally:
    subprocess.run(["chmod", "-R", "u+rwX", str(job)], capture_output=True)
    shutil.rmtree(job, ignore_errors=True)
print(json.dumps(out))
