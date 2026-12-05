"""Registered-success hook probe for the go2, java2, python2 and csharp2 slot cards.

Every go2, java2, python2 and csharp2 slot brief keeps the slot's
registration and requires its hook to return nil; none of them promises
emitted code (Generate never consults the registry at these BASEs). The
runtime file is scored by the slot's driver; this module adds the hook check
to the same build: after the driver compiles, the build looks the slot up in
its BASE package's own registry, calls the registered hook (go2 and csharp2
hooks take a checked ir.Unit, loaded through the compiler's normal Load from a
small declaration of the slot's construct; java2 and python2 hooks take no
argument) and requires a nil return.

At BASE every hook returns its unimplemented error, so the BASE tree is red
here: the build exits 1 and the probe names the error. A hook that is not
registered under the slot's name, that panics, or that returns any error is
red the same way. The go tool missing (exit 127) or the probe killed by a
signal (128+N) stay holds through the scorer's build exit rules.
"""

from __future__ import annotations

LANGUAGES = frozenset({"go2", "java2", "python2", "csharp2"})

SLOTS = frozenset({
    "p01-const-enum-flags", "p02-int-bits", "p03-ranged-int", "p04-floats-compressed",
    "p05-int128-fixed", "p06-strings-bytes", "p07-packet-arrays", "p08-packet-structs-unions",
    "t01-table-scalars", "t04-table-strings-bytes",
})

# Hooks that take the checked unit (func(*ir.Unit) error); the others are func() error.
TAKES_UNIT = frozenset({"go2", "csharp2"})

# How each BASE package's registry yields the hook for a slot name.
_LOOKUP = {
    "go2": "h, ok := slotHooks[name]\n\tif !ok || h == nil {\n\t\treturn false, nil\n\t}\n\treturn true, h(u)",
    "csharp2": "h, ok := slots[name]\n\tif !ok || h == nil {\n\t\treturn false, nil\n\t}\n\treturn true, h(u)",
    "java2": "h, ok := slots[name]\n\tif !ok || h == nil {\n\t\treturn false, nil\n\t}\n\treturn true, h()",
    "python2": ("s, ok := slotRegistry[name]\n\tif !ok || s.Hook == nil || s.Name != name {\n\t\treturn false, nil\n\t}\n"
                "\treturn true, s.Hook()"),
}

# One small valid declaration of each slot's construct, for the hooks that take a unit.
FIXTURES = {
    "p01-const-enum-flags": """package hookprobe

const Limit = 12

enum Mode { Idle, Run, Halt }

flags Switches | max = 8
{ Armed, Cloaked, Damaged }

type Probe
{
    mode     Mode
    switches Switches
    count    uint8 | min = 0, max = Limit
}
""",
    "p02-int-bits": """package hookprobe

type Probe
{
    small bits(9)
    wide  bits(64)
    raw   int32
    count uint16
}
""",
    "p03-ranged-int": """package hookprobe

type Probe
{
    offset int32  | min = -100, max = 100
    level  uint16 = 10 | min = 10, max = 1000
}
""",
    "p04-floats-compressed": """package hookprobe

type Probe
{
    f32_value        float32
    f64_value        float64
    compressed_value float32 | min = 0, max = 10, resolution = 0.01
}
""",
    "p05-int128-fixed": """package hookprobe

type Probe
{
    entity uint128
    span   int128 | min = -1000, max = 1000
    angle  fixed(16, 16) | min = -180, max = 180
    turn   ufixed(16, 16) | min = 0, max = 360
}
""",
    "p06-strings-bytes": """package hookprobe

type Probe
{
    name    string(24)
    payload bytes(16)
}
""",
    "p07-packet-arrays": """package hookprobe

type Probe
{
    corners [4]uint16
    samples [..8]int32 | min = 0, max = 255
    window  [1..4]uint8
}
""",
    "p08-packet-structs-unions": """package hookprobe

type Ring
{
    radius uint16
}

type Slab
{
    width uint8
}

union Shape
{
    ring Ring
    slab Slab
}

type Probe
{
    active bool
    if active
    {
        shape Shape
    }
}
""",
    "t01-table-scalars": """package hookprobe

table Probe
{
    alpha int16 = -7    | min = -1000, max = 1000
    beta  int32 = 12345 | min = -100000, max = 100000
    gamma uint16 = 400  | min = 0, max = 60000
    ready bool
}
""",
    "t04-table-strings-bytes": """package hookprobe

table Probe
{
    title   string(24)
    payload bytes(24)
    seq     int32 = 7 | min = 0, max = 1000
}
""",
}

ACCESS_FILE = "zz_sprint_bench_hook_probe.go"
PROBE_PACKAGE = "internal/sprintbenchhookprobe"
BUILD_TAG = "sprint_bench_hook_probe"


def applies(lang: str, slot: str) -> bool:
    return lang in LANGUAGES and slot in SLOTS


def expected_line(slot: str) -> str:
    return f"sprint-bench hook probe: {slot}: registered, returned nil"


def access_source(lang: str) -> str:
    """The file added to the BASE package: it reads the package's own registry."""
    return f"""//go:build {BUILD_TAG}

// Added by the sprint-bench referee build only: reads this package's slot registry.
package {lang}

import "github.com/mas-bandwidth/schema/v3/ir"

func SprintBenchHookProbe(name string, u *ir.Unit) (bool, error) {{
\t{_LOOKUP[lang]}
}}
"""


def main_source(lang: str) -> str:
    """The probe program: one registry lookup and one hook call, its result on stdout."""
    if lang in TAKES_UNIT:
        imports = '\t"github.com/mas-bandwidth/schema/v3/compiler"\n'
        unit = """\tvar u *ir.Unit
\tloaded, err := compiler.New().Load([]string{os.Args[2]})
\tif err != nil {
\t\tfmt.Fprintf(os.Stderr, "sprint-bench hook probe: %s: the probe declaration does not load: %v\\n", slot, err)
\t\tos.Exit(1)
\t}
\tu = loaded
"""
    else:
        imports, unit = "", "\tvar u *ir.Unit\n"
    return f"""// The sprint-bench referee's hook probe (registered-success contract).
package main

import (
\t"fmt"
\t"os"

{imports}\tprobed "github.com/mas-bandwidth/schema/v3/internal/codegen/{lang}"
\t"github.com/mas-bandwidth/schema/v3/ir"
)

func main() {{
\tslot := os.Args[1]
{unit}\tdefer func() {{
\t\tif r := recover(); r != nil {{
\t\t\tfmt.Fprintf(os.Stderr, "sprint-bench hook probe: %s: the hook panicked: %v\\n", slot, r)
\t\t\tos.Exit(1)
\t\t}}
\t}}()
\tregistered, err := probed.SprintBenchHookProbe(slot, u)
\tif !registered {{
\t\tfmt.Fprintf(os.Stderr, "sprint-bench hook probe: %s: no hook is registered under this slot name\\n", slot)
\t\tos.Exit(1)
\t}}
\tif err != nil {{
\t\tfmt.Fprintf(os.Stderr, "sprint-bench hook probe: %s: the hook returned an error where the brief requires nil: %v\\n", slot, err)
\t\tos.Exit(1)
\t}}
\tfmt.Printf("sprint-bench hook probe: %s: registered, returned nil\\n", slot)
}}
"""


def step(lang: str, slot: str) -> tuple[str, list[tuple[str, str]]]:
    """(shell appended to the build, [(filename, text)] written into .trial-other).

    The shell starts in the build's own directory under the repository and
    returns to it, so it can follow any language's compile step.
    """
    if not applies(lang, slot):
        raise ValueError(f"no registered-success hook probe for {lang}/{slot}")
    assets = [("hook_probe_main.go", main_source(lang)), ("hook_probe_access.go", access_source(lang))]
    declaration = ".trial-other/HookProbe.schema" if lang in TAKES_UNIT else "-"
    if lang in TAKES_UNIT:
        assets.append(("HookProbe.schema", FIXTURES[slot]))
    script = f"""
# Registered-success hook probe: the slot's registered hook must return nil.
cd "${{runtime%/internal/codegen/{lang}/runtime}}"
/bin/rm -rf {PROBE_PACKAGE}
/bin/mkdir {PROBE_PACKAGE}
/bin/cp .trial-other/hook_probe_main.go {PROBE_PACKAGE}/main.go
/bin/cp .trial-other/hook_probe_access.go internal/codegen/{lang}/{ACCESS_FILE}
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOWORK=off GOFLAGS=-mod=readonly \\
    go build -tags "schema_leg_{lang} {BUILD_TAG}" -o .trial-other/hook-probe ./{PROBE_PACKAGE}
hook_reply=$(.trial-other/hook-probe {slot} {declaration})
if [ "$hook_reply" != "{expected_line(slot)}" ]; then
    echo "sprint-bench hook probe: {slot}: the probe ended without its result line" >&2
    exit 1
fi
cd .trial-other
"""
    return script, assets
