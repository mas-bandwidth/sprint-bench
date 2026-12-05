import json
import os
import subprocess
import sys
from pathlib import Path

def main():
    payload = Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes()
    req = json.loads(payload)
    if req["op"] == "slot-hook":
        sys.stdout.buffer.write(Path(".trial-native/hook.json").read_bytes())
        return 0
    if req["op"] in ("generated-layout", "generated-unit"):
        binary = {"original": "original", "alternate": "alternate"}[req["params"]["unit"]]
        mode = ["unit"] if req["op"] == "generated-unit" else []
    else:
        binary, mode = "driver", []
    try:
        child = subprocess.run([str(Path(".trial-native", binary).resolve()), *mode], input=payload)
    except OSError:
        return 92
    if child.returncode < 0:
        os.kill(os.getpid(), -child.returncode)
    return child.returncode

if __name__ == "__main__":
    sys.exit(main())
