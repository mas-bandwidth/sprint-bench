#!/usr/bin/env python3
"""Check the receipt subtree of a local immutable Git release against a private approval manifest."""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import receipt_io
from prove import COLUMNS, FAMILY_COLUMNS


PREFIX = b"perfection/receipts"
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
APPROVAL = re.compile(rb"([0-9a-f]{64})  ([a-z][a-z0-9]*/[a-z0-9]+(?:-[a-z0-9]+)*/([a-z0-9-]+)\.json)")


def approvals(manifest):
    selected = {}
    raw = receipt_io.read_regular(manifest)
    if not raw.endswith(b"\n"):
        raise ValueError("missing approval manifest or final newline")
    for line in raw[:-1].split(b"\n"):
        entry = APPROVAL.fullmatch(line)
        if not entry or entry[3].decode() not in COLUMNS + FAMILY_COLUMNS:
            raise ValueError("invalid approval manifest entry")
        path = PREFIX + b"/" + entry[2]
        if path in selected:
            raise ValueError("repeated approval manifest entry")
        selected[path] = entry[1].decode()
    return selected


def git(repo, *args):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", "-C", repo, *args], env=env, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout


def entries(repo, pin):
    result = {}
    for entry in git(repo, "ls-tree", "-rtz", "--full-tree", pin, "--", PREFIX).split(b"\0"):
        if entry:
            info, path = entry.split(b"\t", 1)
            # Recursive ls-tree also emits ancestor directories of the pathspec.
            if path != PREFIX and not path.startswith(PREFIX + b"/"):
                continue
            if path in result:
                raise ValueError("duplicate Git tree entry")
            result[path] = info.split()
    return result


def verify(repo, basis, candidate, manifest):
    if not all(OID.fullmatch(pin) for pin in (basis, candidate)):
        raise ValueError("full immutable Git object IDs required")
    if git(repo, "cat-file", "-t", basis) != b"commit\n":
        raise ValueError("basis must be a commit")
    kind = git(repo, "cat-file", "-t", candidate)
    if kind == b"commit\n":
        header = git(repo, "cat-file", "commit", candidate).split(b"\n\n", 1)[0]
        parents = [line[7:] for line in header.splitlines() if line.startswith(b"parent ")]
        if parents != [basis.encode()]:
            raise ValueError("release commit must have only the pinned basis as its parent")
    elif kind != b"tree\n":
        raise ValueError("candidate must be a tree or commit")

    selected = approvals(manifest)
    before, after = entries(repo, basis), entries(repo, candidate)
    changed_dirs = set()
    changed_files = set()
    for path in before.keys() | after.keys():
        if before.get(path) == after.get(path):
            continue
        new = after.get(path)
        if not new:
            raise ValueError("receipt subtree deletion")
        if new[:2] == [b"040000", b"tree"]:
            if path in before and before[path][:2] != new[:2]:
                raise ValueError("receipt subtree type changed")
            changed_dirs.add(path)
        else:
            if new[:2] != [b"100644", b"blob"] or (path in before and before[path][:2] != new[:2]):
                raise ValueError("unexpected receipt file mode or object type")
            changed_files.add(path)
    if changed_files != set(selected):
        raise ValueError("changed receipt paths differ from the approval manifest")
    parents = {PREFIX}
    for path, digest in selected.items():
        parents.update((path.rsplit(b"/", 1)[0], path.rsplit(b"/", 2)[0]))
        if receipt_io.digest(git(repo, "cat-file", "blob", after[path][2])) != digest:
            raise ValueError("receipt blob differs from approved bytes")
    if not changed_dirs <= parents:
        raise ValueError("unexpected changed directory in receipt subtree")
    return git(repo, "rev-parse", candidate + "^{tree}").decode().strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--basis", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        tree = verify(args.repo, args.basis, args.candidate, args.manifest)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"release verification failed: {exc}", file=sys.stderr)
        return 1
    print(f"basis={args.basis} candidate={args.candidate} tree={tree}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
