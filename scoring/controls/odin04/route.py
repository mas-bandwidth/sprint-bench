"""Send a single request to its native adapter, without interpreting the response."""
import json
import os
import sys

path = os.environ["SPRINT_BENCH_REQUEST"]
with open(path, "rb") as source:
    payload = json.load(source)
    source.seek(0)
    os.dup2(source.fileno(), sys.stdin.fileno())
target = "./.trial-native/shape" if payload["params"]["layout"] == "ir_shape" else "./.trial-native/driver"
os.execv(target, [target])
