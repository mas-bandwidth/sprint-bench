"""Route one request to its compiled Odin runtime, generated member list, or Go hook."""
import json
import os
import sys

with open(os.environ["SPRINT_BENCH_REQUEST"], "rb") as request:
    op = json.load(request)["op"]
    request.seek(0)
    os.dup2(request.fileno(), sys.stdin.fileno())

root = "./.trial-native/"
if op == "observe-blob-hook":
    command = [root + "producer", "hook", root + "input/Assets.schema"]
elif op == "observe-asset-members":
    command = [root + "members-Assets"]
elif op == "observe-changed-members":
    command = [root + "members-Changed"]
else:
    command = [root + "driver"]
os.execv(command[0], command)
