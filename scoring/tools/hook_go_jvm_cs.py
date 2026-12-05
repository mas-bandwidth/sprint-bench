"""Registered-success hook observation for the go2, java2, python2 and csharp2 slot cards.

Every go2, java2, python2 and csharp2 slot brief keeps the slot's
registration and requires its hook to return nil; none of them promises
emitted code (Generate never consults the registry at these BASEs). The
slot's driver keeps scoring the runtime file. This module adds one more
observation to the same suite:

- build: after the driver compiles, a trusted accessor file is compiled into
  the BASE package itself (so the package's own registry is read, and the
  candidate's files gain no API), with a small program that looks the slot up
  and calls its hook once: go2 and csharp2 hooks with an empty ir.Unit, java2
  and python2 hooks with no argument. The program prints one record,
  {"ok": true, "value": {"registered": R, "returned_success": S}}, where R
  says a hook is registered under the slot's own name and S that calling it
  returned nil (a panic in the hook is recovered and reported as S false).
- launch: a request with op "registered-slot" runs that program; every
  other request runs the original driver launch, unchanged.
- case: the scorer appends that observation after the slot's ledger cases
  (hook_rows below; hook_cases.py names it case-hook-0), expecting R and S
  true; ledgers and card revisions are unchanged.

So BASE's unimplemented hook, a missing or misnamed registration, or a
panicking hook gives a completed reply that differs from the ledger: a named
mismatch on that case. A missing go tool or a killed build stays a hold
through the scorer's build exit rules.
"""

from __future__ import annotations

LANGUAGES = frozenset({"go2", "java2", "python2", "csharp2"})

SLOTS = frozenset({
    "p01-const-enum-flags", "p02-int-bits", "p03-ranged-int", "p04-floats-compressed",
    "p05-int128-fixed", "p06-strings-bytes", "p07-packet-arrays", "p08-packet-structs-unions",
    "t01-table-scalars", "t04-table-strings-bytes",
})

OP = "registered-slot"
KEYS = ("registered", "returned_success")

# Hooks that take a unit (func(*ir.Unit) error); the others are func() error.
TAKES_UNIT = frozenset({"go2", "csharp2"})

# How each BASE package's registry yields a slot's hook: (lookup, registered test, call).
_REGISTRY = {
    "go2": ("hook, present := slotHooks[name]", "present && hook != nil", "hook(&ir.Unit{})"),
    "csharp2": ("hook, present := slots[name]", "present && hook != nil", "hook(&ir.Unit{})"),
    "java2": ("hook, present := slots[name]", "present && hook != nil", "hook()"),
    "python2": ("hook, present := slotRegistry[name]", "present && hook.Name == name && hook.Hook != nil",
                "hook.Hook()"),
}

ACCESS_FILE = "zz_sprint_bench_hook_probe.go"
PROBE_PACKAGE = "internal/sprintbenchhookprobe"
PROBE_BINARY = ".trial-other/hook-probe"
BUILD_TAG = "sprint_bench_hook_probe"


def applies(lang: str, slot: str) -> bool:
    return lang in LANGUAGES and slot in SLOTS


def _check(lang: str, slot: str) -> None:
    if not applies(lang, slot):
        raise ValueError(f"no registered-success hook observation for {lang}/{slot}")


def keys(lang: str, slot: str) -> tuple[str, ...]:
    _check(lang, slot)
    return KEYS


def expected(lang: str, slot: str) -> dict:
    """The reply the brief's contract requires: registered, and the call returned nil."""
    return {"ok": True, "value": dict.fromkeys(keys(lang, slot), True)}


def request(slot: str) -> dict:
    return {"v": 1, "slot": slot, "op": OP, "params": {}, "input": {}}


def hook_rows(lang: str, slot: str) -> list[dict]:
    """The scorer-owned case for this card (scoring/tools/hook_cases.py names it case-hook-0)."""
    rows = [{"request": request(slot), "expected": expected(lang, slot)}]
    if (lang, slot) == ("csharp2", "p02-int-bits"):
        # A carry across the byte boundary checks the two methods independently.
        params = {"schema": {"type": "GeneratedProbe", "fields": [{"name": "n", "kind": "bits", "width": "9"}]}}
        for operation, given, reply in (
            ("generated-encode", {"n": "257"}, {"bytes": "0101", "bits": 9}),
            ("generated-decode", {"bytes": "0101"}, {"n": "257"}),
        ):
            rows.append({"request": {"v": 1, "slot": slot, "op": operation, "params": params, "input": given},
                         "expected": {"ok": True, "value": reply}})
    return rows


def access_source(lang: str) -> str:
    """The file compiled into the BASE package: one lookup in its own registry, one call."""
    lookup, registered, call = _REGISTRY[lang]
    imports = 'import "github.com/mas-bandwidth/schema/v3/ir"\n\n' if lang in TAKES_UNIT else ""
    return f"""//go:build {BUILD_TAG}

// Compiled by the sprint-bench referee build only: it reads this package's slot registry.
package {lang}

{imports}func SprintBenchHookObservation(name string) (registered, returnedSuccess bool) {{
\t{lookup}
\tregistered = {registered}
\tif !registered {{
\t\treturn false, false
\t}}
\tdefer func() {{
\t\tif recover() != nil {{
\t\t\treturnedSuccess = false
\t\t}}
\t}}()
\treturn true, {call} == nil
}}
"""


def main_source(lang: str, slot: str) -> str:
    return f"""// The sprint-bench referee's hook observation (registered-success contract).
package main

import (
\t"encoding/json"
\t"os"

\tprobed "github.com/mas-bandwidth/schema/v3/internal/codegen/{lang}"
)

func main() {{
\tregistered, returnedSuccess := probed.SprintBenchHookObservation("{slot}")
\tvalue := map[string]bool{{"registered": registered, "returned_success": returnedSuccess}}
\tif err := json.NewEncoder(os.Stdout).Encode(map[string]any{{"ok": true, "value": value}}); err != nil {{
\t\tos.Exit(1)
\t}}
}}
"""


# The launch: route the observation request to the probe, everything else unchanged.
ROUTE = r'''
import json
import os
import sys

slot, *original = sys.argv[1:]
with open(os.environ["SPRINT_BENCH_REQUEST"], "rb") as source:
    request = json.load(source)
argv = original
if request.get("slot") == slot and request.get("op") == "registered-slot":
    argv = ["./.trial-other/hook-probe"]
try:
    os.execv(argv[0], argv)
except FileNotFoundError:
    sys.exit(127)
except PermissionError:
    sys.exit(126)
'''


def step(lang: str, slot: str) -> tuple[str, list[tuple[str, str]]]:
    """(shell appended to the build, [(filename, text)] written into .trial-other).

    It starts in the build directory .trial-other under the repository and
    returns there, so it follows any language's own compile step.
    """
    _check(lang, slot)
    assets = [("hook_probe_main.go", main_source(lang, slot)), ("hook_probe_access.go", access_source(lang))]
    script = f"""
# Registered-success hook observation, answered by the op "{OP}" request.
cd "${{runtime%/internal/codegen/{lang}/runtime}}"
/bin/rm -rf {PROBE_PACKAGE}
/bin/mkdir {PROBE_PACKAGE}
/bin/cp .trial-other/hook_probe_main.go {PROBE_PACKAGE}/main.go
/bin/cp .trial-other/hook_probe_access.go internal/codegen/{lang}/{ACCESS_FILE}
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOWORK=off GOFLAGS=-mod=readonly \\
    go build -tags "schema_leg_{lang} {BUILD_TAG}" -o {PROBE_BINARY} ./{PROBE_PACKAGE}
cd .trial-other
"""
    return script, assets


def launch(slot: str, original: list[str]) -> list[str]:
    """The card's launch, with the observation request for this slot sent to the probe."""
    return ["/usr/bin/python3", "-I", "-c", ROUTE, slot, *original]
