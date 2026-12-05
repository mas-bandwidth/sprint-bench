"""Exercise the submitted emitter in the case wall and read its compiled declaration."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

raw = sys.stdin.buffer.read()
request = json.loads(raw)
directory = Path(__file__).resolve().parent
if request["op"] != "describe":
    proc = subprocess.run([sys.executable, "-I", str(directory / "bridge.py"),
                           str(directory / "driver")], input=raw, env=dict(os.environ, P06_ZIG_SPLIT="1"))
    sys.exit(128 - proc.returncode if proc.returncode < 0 else proc.returncode)

with tempfile.TemporaryDirectory() as scratch:
    root = Path(scratch)
    with (root / "fields.zig").open("wb") as source:
        subprocess.run([str(directory / "emit")], input=json.dumps(request["params"]["fields"]).encode(),
                       stdout=source, check=True)
    name = request["input"]["field"]
    if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
        raise ValueError("invalid declaration name")
    template = (directory / "describe.zig").read_text()
    (root / "describe.zig").write_text(template.replace("FIELD_TOKEN", json.dumps(name)))
    subprocess.run(["zig", "build-exe", "describe.zig", "-lc", "-O", "ReleaseSmall",
                    "--cache-dir", "cache", "--global-cache-dir", "global", "-femit-bin=observe"],
                   cwd=root, check=True)
    result = subprocess.run([str(root / "observe")], capture_output=True)
if result.returncode:
    sys.exit(128-result.returncode if result.returncode < 0 else result.returncode)
for line in result.stdout.decode("ascii").splitlines():
    kind, capacity = line.split()
    print(json.dumps({"ok": True, "value": {"layout": kind, "max": capacity}}))
