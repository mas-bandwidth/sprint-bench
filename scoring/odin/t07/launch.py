"""Route one request: an emitter observation to the compiled declarations, anything else to the runtime slot."""
import json
import os
from pathlib import Path

here = Path(__file__).resolve().parent
path = os.environ["SPRINT_BENCH_REQUEST"]
request = json.loads(Path(path).read_bytes())
if request["op"] == "describe":
    unit = request["params"]["unit"]
    names = [request["input"]["table"], request["input"]["field"]]
    if unit not in ("t07pilot", "t07shape"):
        raise SystemExit(2)
    if not all(isinstance(name, str) and name.isidentifier() and name.isascii() for name in names):
        raise SystemExit(2)
    os.execv(here / f"describe-{unit}", [f"describe-{unit}", *names])
os.dup2(os.open(path, os.O_RDONLY), 0)
os.execv(here / "driver", ["driver"])
