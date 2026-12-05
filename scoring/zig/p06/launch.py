"""Exercise the submitted emitter in the case wall and read its compiled declaration."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


# Messages a tool prints about the machine, not the submission (as in toolchains.py).
MACHINE = ("No space left on device", "Cannot allocate memory", "Too many open files")


def refused(proc, what, reason):
    """A step that finished on its own and failed is a completed observation of the
    submitted emitter: one reply naming it (a mismatch against the ledger). A step
    killed by a signal, or stopped by the machine, has no observation: no reply."""
    err = proc.stderr or b""
    sys.stderr.buffer.write(err[-4000:])
    if proc.returncode < 0:
        sys.exit(128 - proc.returncode)
    print(f"p06 describe: {what} exited {proc.returncode}", file=sys.stderr)
    if any(sign.encode() in err for sign in MACHINE):
        sys.exit(1)
    print(json.dumps({"ok": False, "reason": reason}))
    sys.exit(0)


def run(argv, **kwargs):
    try:
        return subprocess.run(argv, stderr=subprocess.PIPE, **kwargs)
    except FileNotFoundError:
        print(f"p06 describe: {argv[0]}: executable file not found", file=sys.stderr)
        sys.exit(127)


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
        emitted = run([str(directory / "emit")], input=json.dumps(request["params"]["fields"]).encode(),
                      stdout=source)
    if emitted.returncode:
        refused(emitted, "the submitted emitter", "emitter_failed")
    name = request["input"]["field"]
    if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
        raise ValueError("invalid declaration name")
    template = (directory / "describe.zig").read_text()
    (root / "describe.zig").write_text(template.replace("FIELD_TOKEN", json.dumps(name)))
    built = run(["zig", "build-exe", "describe.zig", "-lc", "-O", "ReleaseSmall",
                 "--cache-dir", "cache", "--global-cache-dir", "global", "-femit-bin=observe"], cwd=root)
    if built.returncode:
        refused(built, "compiling the emitted declarations", "emitted_declaration_rejected")
    result = run([str(root / "observe")], stdout=subprocess.PIPE)
if result.returncode:
    sys.stderr.buffer.write(result.stderr[-4000:])
    sys.exit(128 - result.returncode if result.returncode < 0 else result.returncode)
for line in result.stdout.decode("ascii").splitlines():
    kind, capacity = line.split()
    print(json.dumps({"ok": True, "value": {"layout": kind, "max": capacity}}))
