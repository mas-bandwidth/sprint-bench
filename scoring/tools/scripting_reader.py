"""Launch a Lua/Moo observer with only its request in the candidate wall."""
import json
import os
import sys


def main(command):
    with open(os.environ["SPRINT_BENCH_REQUEST"], "rb") as stream:
        tokens = json.load(stream)["input"]["tokens"]
    os.chdir(".trial-other")
    try:
        os.execvp(command[0], [*command, *tokens])
    except FileNotFoundError:
        return 127
    except PermissionError:
        return 126


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
