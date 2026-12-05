#!/usr/bin/env python3
"""Toolchain checks for sprint-bench: what must be present before a card runs.

A card is scored only on a machine that has its toolchain, and a scala card
only against the pinned Scala artifacts in scoring/toolchains/scala-coursier.lock.
When something is missing the verdict is a hold with the reason named here,
never a fail: a missing tool or a dependency download says nothing about the
solution.

  python3 scoring/toolchains.py scala verify   # check the cache against the lock
  python3 scoring/toolchains.py scala fetch    # fill it from Maven Central, by pinned URL and SHA-256
  python3 scoring/toolchains.py check <language>

The cache is $COURSIER_CACHE when set, else <sprint-bench cache>/coursier
(~/.cache/sprint-bench/coursier). The runner hands the same directory, with
COURSIER_MODE=offline, to the agent harness, the gate and the referee, so
all three resolve the same files and none of them touches the network.
"""
from __future__ import annotations

import functools
import hashlib
import os
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCALA_LOCK = ROOT / "toolchains" / "scala-coursier.lock"
MAVEN = "https://repo1.maven.org/maven2/"

# Output that means the machine, not the solution, stopped a gate or a build.
# Matched as plain substrings; each is a message a tool prints about itself.
INFRA_SIGNATURES = (
    "Error downloading",                    # coursier: a dependency is not in the cache
    "retryable HTTP error",                 # coursier: the network answered with an error
    "HTTP 429",                             # a rate limit
    "No fallback URL found",                # coursier: offline and not cached
    "missing pinned Scala dependency",      # the referee's own Scala library check
    "No space left on device",
    "executable file not found in $PATH",   # Go's exec: the language tool is missing
    "Temporary failure in name resolution",
    "Too many open files",
    "Cannot allocate memory",
    # dotnet: the SDK could not check its workload manifests and waits (seen in a wall
    # with no passwd entry for the current user). Printed by dotnet about itself, never
    # by a submission's build; a gate or build that shows it says nothing of the code.
    "An issue was encountered verifying workloads",
    # dotnet's app host: it cannot find the .NET runtime (DOTNET_ROOT unset or not
    # exposed to the wall), or not the version the app was built for.
    "You must install .NET to run this application",
    "You must install or update .NET to run this application",
)

# The command each language's gate and referee launch, where it is one
# program on PATH. Languages whose tool arrives through an environment
# variable are checked in hold_reason below.
TOOLS = {
    "scala": ("scala-cli", "javac"),
    "kotlin": ("kotlinc", "javac"),
    "java2": ("javac",),
    "zig": ("zig",),
    "odin": ("odin",),
    "rust2": ("rustc",),
    "js2": ("node",),
    "csharp2": ("dotnet",),
    "c2": ("cc",),
    "cpp2": ("c++",),
}
ENV_TOOLS = {"gdscript": ("godot", "Godot", "GODOT"), "lobster2": ("lobster", None, "LOBSTER"),
             "goose2": ("goose", None, "GOOSE")}


def infra_signature(text: str) -> str:
    """The first infrastructure signature in a tool's output, or ""."""
    for signature in INFRA_SIGNATURES:
        if signature in text:
            return signature
    return ""


def bench_cache() -> Path:
    return Path(os.environ.get("SPRINT_BENCH_CACHE") or os.environ.get("SPRINT_CARDS_CACHE")
                or Path.home() / ".cache" / "sprint-bench")


def coursier_cache() -> Path:
    return Path(os.environ.get("COURSIER_CACHE") or bench_cache() / "coursier")


def scala_lock() -> list[tuple[str, str]]:
    rows = []
    for line in SCALA_LOCK.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            digest, rel = line.split(None, 1)
            rows.append((digest, rel))
    return rows


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _cached(cache: Path, rel: str) -> Path | None:
    # coursier writes <cache>/https/<host>/...; older layouts carry a v1/ level
    for parent in (cache / "https", cache / "v1" / "https"):
        path = parent / "repo1.maven.org" / "maven2" / rel
        if path.is_file():
            return path
    return None


@functools.lru_cache(maxsize=None)
def scala_cache_problem(cache: Path) -> str:
    """"" when the cache holds every locked artifact with its digest, else the first problem."""
    for digest, rel in scala_lock():
        path = _cached(cache, rel)
        if path is None:
            return f"{rel} is not in the Scala cache {cache}"
        if _sha256(path) != digest:
            return f"{rel} in the Scala cache {cache} does not match its pinned SHA-256"
    return ""


def scala_fetch(cache: Path) -> None:
    """Fill the cache from Maven Central: each locked file by URL, kept only if its digest matches."""
    for digest, rel in scala_lock():
        path = _cached(cache, rel)
        if path is not None and _sha256(path) == digest:
            continue
        dest = cache / "https" / "repo1.maven.org" / "maven2" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_name(dest.name + ".part")
        request = urllib.request.Request(MAVEN + rel, headers={"User-Agent": "sprint-bench"})
        with urllib.request.urlopen(request, timeout=120) as resp, part.open("wb") as out:
            shutil.copyfileobj(resp, out)
        if _sha256(part) != digest:
            part.unlink()
            raise SystemExit(f"{MAVEN}{rel}: the download does not match its pinned SHA-256")
        os.replace(part, dest)
        print("fetched", rel)
    scala_cache_problem.cache_clear()


def hold_reason(lang: str) -> str:
    """Why this machine cannot score a card of this language, or "" when it can."""
    for tool in ("go", "git") + TOOLS.get(lang, ()):
        if shutil.which(tool) is None:
            return f"toolchain: {tool} is not on PATH"
    if lang in ENV_TOOLS:
        first, second, variable = ENV_TOOLS[lang]
        named = os.environ.get(variable)
        if not (named and Path(named).is_file()) and not shutil.which(first) and not (second and shutil.which(second)):
            return f"toolchain: {first} is not on PATH and ${variable} names no file"
    if lang == "kotlin" and not os.environ.get("JUNIT_CONSOLE") and not any(
            p.is_file() for p in (Path("/usr/share/java/junit-platform-console-standalone.jar"),
                                  Path.home() / ".local/share/junit/junit-platform-console-standalone.jar")):
        return "toolchain: no JUnit Platform Console jar ($JUNIT_CONSOLE)"
    if lang == "scala":
        problem = scala_cache_problem(coursier_cache())
        if problem:
            return ("toolchain: " + problem +
                    " (run: python3 scoring/toolchains.py scala fetch)")
    return ""


def main(argv: list[str]) -> int:
    if argv[:1] == ["scala"] and argv[1:] in (["verify"], ["fetch"]):
        cache = coursier_cache()
        if argv[1] == "fetch":
            scala_fetch(cache)
        problem = scala_cache_problem(cache)
        print(problem or f"scala cache {cache}: {len(scala_lock())} pinned files present and verified")
        return 1 if problem else 0
    if argv[:1] == ["check"] and len(argv) == 2:
        problem = hold_reason(argv[1])
        print(problem or f"{argv[1]}: toolchain present")
        return 1 if problem else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
