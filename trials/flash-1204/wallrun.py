#!/usr/bin/env python3
"""Remote half of the trial scorer: run one command in sprint-bench's candidate wall (scoring/candidate_wall.py,
main, PR #5) with the tree as the only writable directory and no network. The command's output goes to a file in
the tree (the wall's 1 MiB stream cap is for schema cases; a port transcript is larger), which this parent prints
(bounded) followed by one trailer line: BC-EXIT=<n>, BC-TIMEOUT or BC-WALL-ERROR=<why>.
usage: wallrun.py SPRINT_BENCH_DIR TREE TIMEOUT_SECONDS -- argv..."""
import os, sys
from pathlib import Path
sb, tree, timeout = sys.argv[1], Path(sys.argv[2]), float(sys.argv[3])
argv = sys.argv[5:]
sys.path.insert(0, str(Path(sb) / "scoring"))
import candidate_wall, subprocess
CAP = 64 << 20
env = dict(os.environ)
sdk = next((p for p in ("/opt/nova/sdk", str(Path.home() / "sdk")) if Path(p).is_dir() and not Path(p).is_symlink()), None)
if sdk is None:
    print("BC-WALL-ERROR=no sdk directory"); sys.exit(0)
env["SPRINT_BENCH_TOOLCHAINS"] = sdk
out = tree / ".bc-out"
try:
    r = candidate_wall.run(["/bin/sh", "-c", 'exec "$@" > /work/.bc-out 2>&1', "bc"] + argv, tree, env, timeout or None)
except subprocess.TimeoutExpired:
    print("BC-TIMEOUT"); sys.exit(0)
except candidate_wall.WallError as e:
    print("BC-WALL-ERROR=" + str(e).replace("\n", " ")[:300]); sys.exit(0)
if out.is_symlink() or not out.is_file():
    print("BC-WALL-ERROR=no output file"); sys.exit(0)
if out.stat().st_size > CAP:
    print("BC-WALL-ERROR=output over 64 MiB"); sys.exit(0)
sys.stdout.buffer.write(out.read_bytes())
sys.stdout.buffer.write(b"\n")
sys.stdout.flush()
print(f"BC-EXIT={r.returncode}")
