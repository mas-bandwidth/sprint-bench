"""Generator hook observations for the native family (c2, cpp2, rust2, odin).

Each observation calls the slot hook the card's brief names, inside its own
BASE package, and reports typed metadata about the result:

- registered-success (c2, cpp2): {"registered", "returned_success"}: the
  slot's registration is present in the package registry, and calling it
  returned nil.
- registered-success with a stipulated return (rust2): {"registered",
  "returned_success", "nil_files"}: the hook, called on a unit, returned a nil
  error and a nil output map. An empty hook is the contracted result.
- typed-hook-return (odin p03): {"returned_success", "nil_unit_refused"}:
  emitRangedInt returned nil for a non-nil unit and an error for a nil unit.

The build phase runs the card's normal build, then compiles an observer: a
probe file added to the package with `go build -overlay` (it replaces any
candidate file of the same name) and a main program that prints one reply,
{"ok": true, "value": {...}}. The scorer appends one hook case for the card
(hook_rows, through tools/hook_cases.py; never a ledger row), whose request,
op OP for the card's slot, the normal launch routes to the observer; every
other request runs the card's normal launch. The trusted parent compares the
reply like any other case, so
the untouched BASE hook (which returns its named unimplemented error) is one
completed reply with returned_success false: a named mismatch on that case,
while every other reply is unchanged. A hook that panics is recovered and
observed as not returning success. A missing tool or an observer that cannot
start stays a hold.
"""
from __future__ import annotations

MODULE = "github.com/mas-bandwidth/schema/v3"
OP = "registered-slot"
PKG_FILE = "hook_observer_pkg.go.txt"
MAIN_FILE = "hook_observer_main.go.txt"
# The overlay target inside the candidate package directory, and the
# observer's directory and binary relative to the module root.
OVERLAY_NAME = "zz_sprint_bench_hook_observer.go"
OBSERVER_DIR = ".trial-hook"
OBSERVER = OBSERVER_DIR + "/inspect"

# Slots whose served brief carries the registered-success contract. Every
# c2/cpp2/rust2 brief for these slots says: keep the single registration and
# make the hook report success (c2, cpp2: return nil; rust2: return nil, nil).
REGISTERED_SLOTS = frozenset({
    "p01-const-enum-flags", "p02-int-bits", "p03-ranged-int", "p04-floats-compressed",
    "p05-int128-fixed", "p06-strings-bytes", "p07-packet-arrays", "p08-packet-structs-unions",
    "t01-table-scalars", "t04-table-strings-bytes",
})
REGISTERED_LANGS = frozenset({"c2", "cpp2", "rust2"})
# (lang, slot) pairs with a typed-hook-return contract.
TYPED_RETURN = frozenset({("odin", "p03-ranged-int")})


def applies(lang: str, slot: str) -> bool:
    return (lang in REGISTERED_LANGS and slot in REGISTERED_SLOTS) or (lang, slot) in TYPED_RETURN


def _check(lang, slot):
    if not applies(lang, slot):
        raise ValueError(f"no hook contract for {lang}/{slot}")


def keys(lang: str, slot: str) -> tuple[str, ...]:
    _check(lang, slot)
    if lang == "odin":
        return ("returned_success", "nil_unit_refused")
    if lang == "rust2":
        return ("registered", "returned_success", "nil_files")
    return ("registered", "returned_success")


def expected(lang: str, slot: str) -> dict:
    """The reply the brief's contract requires (every observed property true)."""
    return {"ok": True, "value": dict.fromkeys(keys(lang, slot), True)}


def hook_rows(lang: str, slot: str) -> list[dict]:
    """The scorer's hook case for this card (tools/hook_cases.py appends it after the ledger)."""
    request = {"v": 1, "slot": slot, "op": OP, "params": {}, "input": {}}
    return [{"request": request, "expected": expected(lang, slot)}]


def _package_observer(lang: str, slot: str) -> str:
    _check(lang, slot)
    needs_ir = lang in ("rust2", "odin")
    out = [f"package {lang}", ""]
    if needs_ir:
        out += [f'import "{MODULE}/ir"', ""]
    out += ["// SprintBenchHookObservation calls the slot hook and reports what it returned.",
            "func SprintBenchHookObservation() (observation map[string]bool) {"]
    out.append("\tobservation = map[string]bool{" + ", ".join(f'"{k}": false' for k in keys(lang, slot)) + "}")
    # A hook that panics did not return success: the observation stays as filled so far.
    out += ["\tdefer func() { _ = recover() }()"]
    if lang == "odin":
        out += ['\tobservation["returned_success"] = emitRangedInt(&ir.Unit{Package: "probe"}) == nil',
                '\tobservation["nil_unit_refused"] = emitRangedInt(nil) != nil']
    else:
        lookup = f'slotHookFor("{slot}")' if lang == "c2" else f'slotHooks["{slot}"]'
        out += [f"\thook, present := {lookup}",
                '\tobservation["registered"] = present && hook != nil',
                '\tif !observation["registered"] {', "\t\treturn", "\t}"]
        if lang == "rust2":
            out += ['\tfiles, err := hook(&ir.Unit{Package: "probe"})',
                    '\tobservation["nil_files"] = files == nil',
                    '\tobservation["returned_success"] = err == nil']
        else:
            out += ['\tobservation["returned_success"] = hook() == nil']
    out += ["\treturn", "}", ""]
    return "\n".join(out)


def sources(lang: str, slot: str) -> list[tuple[str, str]]:
    """(filename, text) of the two observer sources, written into the build's work directory."""
    main = ("package main\n\nimport (\n\t\"encoding/json\"\n\t\"os\"\n\n"
            f"\ttarget \"{MODULE}/internal/codegen/{lang}\"\n)\n\n"
            "func main() {\n\tobservation := target.SprintBenchHookObservation()\n"
            "\tif err := json.NewEncoder(os.Stdout).Encode(map[string]any{\"ok\": true, \"value\": observation}); err != nil {\n"
            "\t\tos.Exit(1)\n\t}\n}\n")
    return [(PKG_FILE, _package_observer(lang, slot)), (MAIN_FILE, main)]


def build_step(lang: str, slot: str, package_dir: str) -> str:
    """Shell text, appended to the card's build, that compiles the observer.

    package_dir is a shell expression for the candidate package directory
    (absolute). The observer sources are in the current directory under
    PKG_FILE and MAIN_FILE. A package that does not compile with the observer
    fails the build (a red); a missing go is the shell's 127 (a hold).
    """
    _check(lang, slot)
    return f'''
# Generator hook observer ({lang}/{slot}): compiled within the card's BASE package.
hook_pkg={package_dir}
hook_module="${{hook_pkg%/internal/codegen/*}}"
hook_work="$PWD"
/bin/mkdir "$hook_module/{OBSERVER_DIR}" "$hook_module/{OBSERVER_DIR}/src"
/bin/mv {MAIN_FILE} "$hook_module/{OBSERVER_DIR}/src/main.go"
/usr/bin/python3 -I -c 'import json, sys; json.dump({{"Replace": {{sys.argv[1]: sys.argv[2]}}}}, sys.stdout)' \\
    "$hook_pkg/{OVERLAY_NAME}" "$hook_work/{PKG_FILE}" > "$hook_work/hook_overlay.json"
(cd "$hook_module" && CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=readonly \\
    go build -tags schema_leg_{lang} -overlay "$hook_work/hook_overlay.json" -o "$hook_module/{OBSERVER}" ./{OBSERVER_DIR}/src)
/bin/rm -rf "$hook_module/{OBSERVER_DIR}/src" "$hook_work/hook_overlay.json" "$hook_work/{PKG_FILE}"
'''


# Runs in the case wall from the candidate root. The parent owns the comparison.
ROUTE = r'''import json
import os
import sys

slot, op, observer, *original = sys.argv[1:]
with open(os.environ["SPRINT_BENCH_REQUEST"], "rb") as source:
    request = json.load(source)
argv = [observer] if request.get("slot") == slot and request.get("op") == op else original
try:
    os.execv(argv[0], argv)
except FileNotFoundError:
    sys.exit(127)
except PermissionError:
    sys.exit(126)
'''


def wrap_launch(lang: str, slot: str, launch: list[str]) -> list[str]:
    """The card's launch, with OP requests for this slot sent to the observer."""
    _check(lang, slot)
    if not launch[0].startswith("/"):
        raise ValueError("the wrapped launch must name an absolute executable")
    return ["/usr/bin/python3", "-I", "-c", ROUTE, slot, OP, "./" + OBSERVER, *launch]
