"""Send the generated assembly the same request protocol as the isolated C# driver."""
import json
import os
from pathlib import Path
import subprocess
import sys


def main(original):
    with open(os.environ["SPRINT_BENCH_REQUEST"], "rb") as stream:
        request = json.load(stream)
    if request.get("slot") != "p02-int-bits" or request.get("op") not in ("generated-encode", "generated-decode"):
        os.execv(original[0], original)
    # All comparison remains in the external parent. Transform only the operation.
    request["op"] = request["op"].removeprefix("generated-")
    work = Path(".trial-other")
    command = [sys.executable, "-I", "line_bridge.py", "p02-int-bits",
               "dotnet", "generated/out/driver.dll"]
    proc = subprocess.run(command, cwd=work, input=json.dumps(request).encode() + b"\n")
    if proc.returncode < 0:
        os.kill(os.getpid(), -proc.returncode)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
