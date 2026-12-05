"""Route the additional Go observations to their separately built native executable."""
import json
import os
import sys
from pathlib import Path

def main():
    with open(os.environ["SPRINT_BENCH_REQUEST"], "rb") as source:
        request = json.load(source)
    if request["op"] in {"inspect-decode", "inspect-encode"}:
        name = {"template": "p06-template", "packet": "p06-packet"}[request["params"]["surface"]]
        program = str(Path(".trial-other", name))
        os.execv(program, [program])
    os.execv(sys.argv[1], sys.argv[1:])

if __name__ == "__main__":
    main()
