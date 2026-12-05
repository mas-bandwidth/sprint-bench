"""Generator hook checks for the native family (c2, cpp2, rust2, odin).

Each check calls the slot hook the card's brief names, inside its own BASE
package, and requires the result the brief contracts:

- registered-success (c2, cpp2): the slot's single registration is present in
  the package registry and calling it returns nil.
- registered-success with a stipulated return (rust2): the registry entry is
  the slot's named hook function and calling it on a unit returns exactly
  (nil, nil). An empty hook is the contracted result, not a defect.
- typed-hook-return (odin p03): emitRangedInt returns nil for a non-nil unit
  and an error for a nil unit.

The BASE hook returns its named unimplemented error, so on the untouched BASE
every check fails with a named cause. The check runs in the build phase: a
probe file is added to the package with `go build -overlay` (it replaces any
candidate file of the same name) and a small main program calls it. The probe
prints one line; the build accepts only the exact success line for this slot,
so a hook that exits the process, panics or returns an error fails the build,
and the probe's own exit status never reaches the scorer (a failed check is
exit 1, a completed red; a missing `go` stays the shell's 127, a hold).
"""
from __future__ import annotations

import re

MODULE = "github.com/mas-bandwidth/schema/v3"
PKG_FILE = "hook_probe_pkg.go.txt"
MAIN_FILE = "hook_probe_main.go.txt"
# The overlay target inside the candidate package directory.
OVERLAY_NAME = "zz_sprint_bench_hook_probe.go"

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


def success_line(slot: str) -> str:
    return "hook-probe ok " + slot


def rust2_hook_name(slot: str) -> str:
    """The rust2 hook function a slot's file defines: p07-packet-arrays -> slotP07PacketArrays."""
    if not re.fullmatch(r"[ptf][0-9]{2}(-[a-z0-9]+)+", slot):
        raise ValueError("invalid slot: " + slot)
    return "slot" + "".join(part[:1].upper() + part[1:] for part in slot.split("-"))


_RECOVER = '''	defer func() {
		if r := recover(); r != nil {
			fmt.Fprintln(os.Stderr, "hook-probe: the hook panicked:", r)
			said = "the hook panicked"
		}
	}()
'''


def _package_probe(lang: str, slot: str) -> str:
    ok = success_line(slot)
    head = f"package {lang}\n\nimport (\n\t\"fmt\"\n\t\"os\"\n"
    if lang == "rust2":
        head += '\t"reflect"\n\n\t"github.com/mas-bandwidth/schema/v3/ir"\n'
    elif lang == "odin":
        head += '\n\t"github.com/mas-bandwidth/schema/v3/ir"\n'
    head += ")\n\n// SprintBenchHookProbe calls the slot hook and reports whether it kept its contract.\n"
    head += "func SprintBenchHookProbe() (said string) {\n" + _RECOVER
    if lang == "c2":
        body = f'''	hook, ok := slotHookFor("{slot}")
	if !ok || hook == nil {{
		return "no hook is registered for {slot}"
	}}
	if err := hook(); err != nil {{
		fmt.Fprintln(os.Stderr, "hook-probe: the hook returned:", err)
		return "the registered hook returned an error"
	}}
	return "{ok}"
'''
    elif lang == "cpp2":
        body = f'''	hook, ok := slotHooks["{slot}"]
	if !ok || hook == nil {{
		return "no hook is registered for {slot}"
	}}
	if err := hook(); err != nil {{
		fmt.Fprintln(os.Stderr, "hook-probe: the hook returned:", err)
		return "the registered hook returned an error"
	}}
	return "{ok}"
'''
    elif lang == "rust2":
        name = rust2_hook_name(slot)
        body = f'''	hook, ok := slotHooks["{slot}"]
	if !ok || hook == nil {{
		return "no hook is registered for {slot}"
	}}
	if reflect.ValueOf(hook).Pointer() != reflect.ValueOf({name}).Pointer() {{
		return "the registry entry for {slot} is not {name}"
	}}
	out, err := hook(&ir.Unit{{Package: "probe"}})
	if err != nil {{
		fmt.Fprintln(os.Stderr, "hook-probe: the hook returned:", err)
		return "the registered hook returned an error"
	}}
	if out != nil {{
		return "the registered hook returned a non-nil output map"
	}}
	return "{ok}"
'''
    elif (lang, slot) == ("odin", "p03-ranged-int"):
        body = f'''	if err := emitRangedInt(&ir.Unit{{Package: "probe"}}); err != nil {{
		fmt.Fprintln(os.Stderr, "hook-probe: emitRangedInt returned:", err)
		return "emitRangedInt returned an error for a non-nil unit"
	}}
	if err := emitRangedInt(nil); err == nil {{
		return "emitRangedInt returned nil for a nil unit"
	}}
	return "{ok}"
'''
    else:
        raise ValueError(f"no hook contract for {lang}/{slot}")
    return head + body + "}\n"


def applies(lang: str, slot: str) -> bool:
    return (lang in REGISTERED_LANGS and slot in REGISTERED_SLOTS) or (lang, slot) in TYPED_RETURN


def sources(lang: str, slot: str) -> list[tuple[str, str]]:
    """(filename, text) of the two probe sources, written into the build's work directory."""
    if not applies(lang, slot):
        raise ValueError(f"no hook contract for {lang}/{slot}")
    main = ("package main\n\nimport (\n\t\"fmt\"\n\n"
            f"\tprobe \"{MODULE}/internal/codegen/{lang}\"\n)\n\n"
            "func main() {\n\tfmt.Println(probe.SprintBenchHookProbe())\n}\n")
    return [(PKG_FILE, _package_probe(lang, slot)), (MAIN_FILE, main)]


def step(lang: str, slot: str, package_dir: str, main_dir: str) -> str:
    """Shell text that builds and runs the probe; ends the build with status 1 on a broken hook.

    package_dir is a shell expression for the candidate package directory
    (absolute), main_dir one for a fresh directory inside the module, given
    relative to the module root (it starts with ./). The probe sources are in
    the current directory under PKG_FILE and MAIN_FILE.
    """
    if not applies(lang, slot):
        raise ValueError(f"no hook contract for {lang}/{slot}")
    expect = success_line(slot)
    return f'''
# Generator hook check ({lang}/{slot}): call the slot hook under its BASE package.
hook_pkg={package_dir}
hook_module="${{hook_pkg%/internal/codegen/*}}"
hook_work="$PWD"
/bin/mkdir "$hook_module/{main_dir}"
/bin/mv {MAIN_FILE} "$hook_module/{main_dir}/main.go"
/usr/bin/python3 -I -c 'import json, sys; json.dump({{"Replace": {{sys.argv[1]: sys.argv[2]}}}}, sys.stdout)' \\
    "$hook_pkg/{OVERLAY_NAME}" "$hook_work/{PKG_FILE}" > "$hook_work/hook_overlay.json"
(cd "$hook_module" && CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=readonly \\
    go build -tags schema_leg_{lang} -overlay "$hook_work/hook_overlay.json" -o "$hook_work/hook-probe" ./{main_dir})
hook_said=$("$hook_work/hook-probe" </dev/null) || {{ echo "hook-probe: {lang}/{slot}: the probe exited $?" >&2; exit 1; }}
if [ "$hook_said" != "{expect}" ]; then
    echo "hook-probe: {lang}/{slot}: $hook_said" >&2
    exit 1
fi
/bin/rm -rf "$hook_module/{main_dir}" "$hook_work/hook-probe" "$hook_work/hook_overlay.json" "$hook_work/{PKG_FILE}"
'''
