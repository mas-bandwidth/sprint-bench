"""Runner-side recipes for the twelve *2 runtime ABIs and GDScript.

p03 drivers speak the JSON request directly. The bridged packet slots
(BRIDGED) run the language's own <lang>/driver_<tag>.<ext> under
tools/line_bridge.py, which turns the JSON request into a token line. The
driver is written into the build directory under the p03 adapter's filename,
so each language builds and runs it exactly as it builds and runs p03; a
language whose bridged build differs sets an entry in _BRIDGED_OVERRIDES.
"""

import json
from pathlib import Path

import hook_go_jvm_cs
import hook_scripting
import hook_native

P03 = "p03-ranged-int"
TOKEN_SLOTS = frozenset({"p01-const-enum-flags", "p05-int128-fixed", "p07-packet-arrays", "p08-packet-structs-unions",
                         "t01-table-scalars", "t04-table-strings-bytes"})
BRIDGED = TOKEN_SLOTS | frozenset({"p02-int-bits", "p04-floats-compressed", "p06-strings-bytes"})

# (extension of the candidate implementation, adapter filename, build, launch).
# Scripts run only inside the candidate tree, from its own build output.
_RECIPES = {
    "c2": ("h", "driver.c", """
set -- driver.c
if [ -f "$runtime/$slot.c" ]; then /bin/cp "$runtime/$slot.c" .; set -- "$@" "$slot.c"; fi
/usr/bin/cc -B/usr/bin/ -std=c11 -O1 -Wall -Werror -o driver "$@"
""", "./driver"),
    "cpp2": ("hpp", "driver.cpp", """
set -- driver.cpp
if [ -f "$runtime/$slot.c" ]; then /bin/cp "$runtime/$slot.c" "$slot.cpp"; set -- "$@" "$slot.cpp"; fi
/usr/bin/c++ -B/usr/bin/ -std=c++20 -O1 -Wall -Werror -DP03_HEADER_INCLUDED -include "$slot.hpp" -o driver "$@"
""", "./driver"),
    "go2": ("go", "driver.go", """
printf 'module trial\n\ngo 1.26\n' > go.mod
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go "$slot.go"
""", "./driver"),
    "rust2": ("rs", "driver.rs", "rustc -C linker=/usr/bin/cc -C link-arg=-B/usr/bin/ --edition 2021 -O -C debuginfo=0 -o driver driver.rs", "./driver"),
    "python2": ("py", "driver.py", """python3 -B -c 'import ast, pathlib, sys; ast.parse(pathlib.Path(sys.argv[1]).read_text())' "$slot.py" """,
                'python3 -B driver.py "$PWD/$slot.py"'),
    "java2": ("java", "Driver.java", """
/bin/mkdir classes
javac --release 21 -encoding UTF-8 -d classes Driver.java "$slot.java"
""", "java -cp classes schema.Driver"),
    "csharp2": ("cs", "driver.cs", """
dotnet build driver.csproj -c Release --nologo -o out \
    -p:ImportDirectoryBuildProps=false -p:ImportDirectoryBuildTargets=false
/bin/rm -rf obj
""", "dotnet out/driver.dll"),
    "js2": ("mjs", "driver.mjs", 'node --check "$slot.mjs"', 'node driver.mjs "$PWD/$slot.mjs"'),
    "lua2": ("lua", "driver.lua", """lua -e 'assert(loadfile("slot_p03-ranged-int.lua", "t"))'""",
             'lua driver.lua "$PWD/$slot.lua"'),
    "moo2": ("moo", "driver.moo", 'moo "$slot.moo"', """moo driver.moo -a "$(/usr/bin/od -An -v -tx1 < "$SPRINT_BENCH_REQUEST" | /usr/bin/tr -d '[:space:]')" """),
    "goose2": ("goose", "driver.goose", """
goose check "$slot.goose"
/bin/cp "$slot.goose" p03.goose
goose check driver.goose
""", "goose run driver.goose"),
    "lobster2": ("lobster", "driver.lobster", """
lobster --pak "$slot.lobster"
lobster --pak driver.lobster
""", "lobster driver.lobster"),
}

# Per-language changes for the bridged slots: {lang: {slot: (compiler, runner, filename)}}.
# The compiler and runner see $slot (slot_<slot>) and $tag (p02, ...); the
# runner gets the bridge's tokens as "$@".
_BRIDGED_OVERRIDES: dict[str, dict[str, tuple[str, str, str]]] = {}
# lua2's p03 build checks slot_p03-ranged-int.lua by name; the bridged build checks $slot.lua.
_BRIDGED_OVERRIDES["lua2"] = {s: ("""lua -e "assert(loadfile('$slot.lua', 't'))" """, 'lua driver.lua "$PWD/$slot.lua"', "driver.lua")
                              for s in BRIDGED}

# csharp2: driver.csproj compiles exactly driver.cs and slot_p03-ranged-int.cs,
# so the bridged slot's runtime file is built under that second name.
_BRIDGED_OVERRIDES["csharp2"] = {slot: ("""
/bin/cp "$slot.cs" slot_p03-ranged-int.cs
""" + _RECIPES["csharp2"][2], _RECIPES["csharp2"][3], _RECIPES["csharp2"][1]) for slot in sorted(BRIDGED)}

# moo2's p03 runner hands the driver the request file as one hex argument;
# the bridged drivers read the bridge's tokens as script arguments instead.
_BRIDGED_OVERRIDES["moo2"] = {slot: ('moo "$slot.moo"', "moo driver.moo -a", "driver.moo") for slot in sorted(BRIDGED)}

# goose2: the slot file is imported as `import .<tag>;`, and goose takes
# program arguments only after `--`.
_BRIDGED_OVERRIDES["goose2"] = {s: ("""
goose check "$slot.goose"
/bin/cp "$slot.goose" "$tag.goose"
goose check driver.goose
""", "goose run driver.goose --", "driver.goose") for s in sorted(BRIDGED)}

# lobster2: lobster hands a program its own arguments only after "--", and it prints
# compile warnings on stdout, so the runner drops those lines from the one-line reply.
# The runner ends with lobster's own exit status, never the filter's: a driver whose every
# line was a warning printed no record (the bridge's missing-output), not a failure, and a
# nonzero exit, a missing tool (127) or a signal reach the bridge as they happened.
_LOBSTER2_RUNNER = ("lobster2_reply() { out=$(lobster driver.lobster -- \"$@\"); status=$?; "
                    "if [ -n \"$out\" ]; then printf '%s\\n' \"$out\" | "
                    "grep -v -E '^[^ ]+[.]lobster[(][0-9]+[)]: warning: ' || :; fi; "
                    "exit \"$status\"; }; lobster2_reply")
_BRIDGED_OVERRIDES["lobster2"] = {s: (_RECIPES["lobster2"][2], _LOBSTER2_RUNNER, "driver.lobster") for s in BRIDGED}

# go2 rendered slot templates. A go2 slot whose card asks for code in
# runtime/<slot>.go.tmpl gets a trusted go2/driver_<tag>_template.go. The build
# renders the shared runtime.go.tmpl and the slot's .go.tmpl as package main into
# template/, beside that driver, and builds them apart from the standalone file
# (their names may repeat the standalone file's) as driver_template. A request
# whose params carry "surface": "template" is answered by driver_template: the
# bridged slots' token line ends in "template" (tools/line_bridge.py); p03 reads
# the request itself. A template that does not compile (go build exit 1) leaves
# a driver_template that refuses every template request as template_build_failed,
# so the standalone rows are still scored and the first template row is a named
# mismatch; any other go build ending (a signal, a missing tool) ends the build.
GO2_TEMPLATE_SURFACE = "template"
_GO2_TEMPLATE_BUILD = """/bin/mkdir template
/usr/bin/sed 's/{{.Package}}/main/g' "$runtime/../runtime.go.tmpl" > template/foundation.go
/usr/bin/sed 's/{{.Package}}/main/g' "$runtime/$slot.go.tmpl" > template/slot_template.go
/bin/mv trial_template.go template/driver.go
set +e
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver_template ./template
status=$?
set -e
if [ "$status" -eq 1 ]; then
    /bin/mv trial_template_fallback.sh driver_template
    /bin/chmod 755 driver_template
elif [ "$status" -ne 0 ]; then
    exit "$status"
fi
"""
# Bridged slots: the bridge's token line ends in "template" for a template request.
_GO2_TEMPLATE_RUNNER = ('trial_go2_route() { last=; for last in "$@"; do :; done; '
                        'if [ "$last" = template ]; then exec ./driver_template "$@"; fi; '
                        'exec ./driver "$@"; }; trial_go2_route')
# p03: the driver reads the JSON request; the route reads its params.surface.
_GO2_TEMPLATE_P03_ROUTE = ("import json, os, sys\n"
                           "params = json.load(open(os.environ['SPRINT_BENCH_REQUEST'], 'rb')).get('params')\n"
                           "sys.exit(0 if isinstance(params, dict) and params.get('surface') == 'template' else 1)")


def go2_template_driver(root, slot):
    """The trusted template driver of a go2 slot, or None when the slot has none."""
    driver = Path(root) / "go2" / f"driver_{slot.split('-', 1)[0]}_template.go"
    return driver if driver.is_file() else None


def _card_paths(root, lang, slot):
    """PATHS of the one card of this language and slot ([] when there is none)."""
    for card in sorted((Path(root).parent / "cards" / lang).glob("*.md")):
        text = card.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\n---\n" not in text[4:]:
            continue
        front, body = text[4:].split("\n---\n", 1)
        if f"slot: {slot}" not in front.splitlines():
            continue
        for line in body.splitlines():
            if line.startswith("PATHS: "):
                return [path.strip() for path in line[len("PATHS: "):].split(",")]
        return []
    return []


def go2_template_problem(root, lang, slot, ledger):
    """"" when a go2 card's rendered template is scored, else why the pair is unsupported.

    A go2 card whose PATHS name a .go.tmpl asks for code the standalone driver never
    compiles. It is staged only with its trusted template driver and with at least
    one ledger row on the template surface; otherwise a candidate that leaves the
    template at the BASE stub could be green.
    """
    if lang != "go2" or not any(path.endswith(".go.tmpl") for path in _card_paths(root, lang, slot)):
        return ""
    if go2_template_driver(root, slot) is None:
        return (f"unsupported trial pair: {lang}/{slot}: its PATHS name a .go.tmpl and "
                f"go2/driver_{slot.split('-', 1)[0]}_template.go is missing")
    for line in Path(ledger).read_text(encoding="utf-8").splitlines():
        if line.strip():
            params = json.loads(line).get("request", {}).get("params")
            if isinstance(params, dict) and params.get("surface") == GO2_TEMPLATE_SURFACE:
                return ""
    return (f"unsupported trial pair: {lang}/{slot}: its PATHS name a .go.tmpl and its ledger "
            f'has no row with "surface": "{GO2_TEMPLATE_SURFACE}"')


# These assets are public protocol adapters and compiler inputs, selected here
# by name. Candidate files are opened only by the argv executed by the runner.
def recipe(lang, slot, root):
    root = Path(root)
    if lang == "gdscript":
        from trial_gd import recipe as gdscript_recipe
        return gdscript_recipe(slot, root)
    if lang not in _RECIPES or (slot != P03 and slot not in BRIDGED):
        raise ValueError(f"unsupported trial pair: {lang}/{slot}")

    extension, filename, compiler, runner = _RECIPES[lang]
    tag = slot.split("-", 1)[0]
    if slot == P03:
        driver = root / ("c2/driver.c" if lang == "cpp2" else f"{lang}/{filename}")
    else:
        compiler, runner, filename = _BRIDGED_OVERRIDES.get(lang, {}).get(slot, (compiler, runner, filename))
        suffix = filename.rsplit(".", 1)[1]
        driver = root / lang / f"driver_{tag}.{suffix}"
        if lang in {"c2", "cpp2"} and slot in TOKEN_SLOTS:
            driver = root / "c2/driver_tokens.c"
            if lang == "c2":
                compiler = f"""python3 -I materialize_runtime.py "$runtime/../runtime.go"
/usr/bin/cc -B/usr/bin/ -std=c11 -O1 -Wall -Werror -DSLOT_HEADER='"slot_{slot}.h"' -DSLOT_RUN=c2_{tag}_run driver.c c2_runtime.c -o driver"""
            else:
                compiler = f"""cp "$runtime/../cpp2_runtime.hpp" .
/usr/bin/c++ -B/usr/bin/ -std=c++20 -O1 -Wall -Werror -I"$runtime" -DSLOT_HEADER='"cpp2_runtime.hpp"' -DSLOT_RUN=cpp2rt::{tag}_run driver.cpp -o driver"""
        if lang in {"python2", "lua2", "go2"} and slot in TOKEN_SLOTS:
            driver = root / lang / f"driver_tokens.{suffix}"
        if lang == "lua2" and slot == "t01-table-scalars":
            driver = root / lang / "driver_t01.lua"
            compiler += '\npython3 -I assemble_t01.py "$runtime"'
        if lang == "go2" and slot == "p07-packet-arrays":
            driver = root / lang / "driver_p07.go"  # the token driver, plus the packet-end token check
        if lang == "moo2" and slot in TOKEN_SLOTS:
            driver = root / lang / "driver_tokens.moo"
            # At BASE the foundation and slots share one lexical Moo2 table.
            # Return the native entry only from this isolated runner module.
            hook = "slot_" + slot.replace("-", "_")
            compiler = ('/bin/cat "$runtime/../runtime.moo" "$slot.moo" > candidate_slot.moo\n'
                        f"printf '\\nreturn {{ run = Moo2.{hook} }}\\n' >> candidate_slot.moo\n"
                        'moo candidate_slot.moo')
        if not driver.exists():
            raise ValueError(f"unsupported trial pair: {lang}/{slot}")
    assets = [(filename, driver)]
    template_assets = []
    if lang == "lua2" and slot == "t01-table-scalars":
        assets.append(("assemble_t01.py", root / lang / "assemble_t01.py"))
    template_driver = go2_template_driver(root, slot) if lang == "go2" else None
    if template_driver is not None:
        assets.append(("trial_template.go", template_driver))
        reply = '{"ok":false,"reason":"template_build_failed"}' if slot == P03 else "refuse template_build_failed"
        template_assets.append(("trial_template_fallback.sh", f"#!/bin/sh\nprintf '%s\\n' '{reply}'\n"))
        compiler += _GO2_TEMPLATE_BUILD
        if slot != P03:
            runner = _GO2_TEMPLATE_RUNNER
    if lang == "goose2" and slot in {"t01-table-scalars", "t04-table-strings-bytes"}:
        assets.append(("table_transport.goose", root / "goose2/table_transport.goose"))
    if lang == "c2" and slot in TOKEN_SLOTS:
        assets.append(("materialize_runtime.py", root / "c2/materialize_runtime.py"))
    if lang == "csharp2":
        assets += [(name, root / lang / name) for name in ("NuGet.Config", "global.json", "driver.csproj")]
    probe_assets = []
    if hook_go_jvm_cs.applies(lang, slot):
        # The brief keeps the slot registered and requires its hook to return nil:
        # the build also compiles the hook observation (tools/hook_go_jvm_cs.py).
        probe, probe_assets = hook_go_jvm_cs.step(lang, slot)
        compiler += probe

    elif hook_scripting.applies(lang, slot):
        probe, probe_assets = hook_scripting.step(lang, slot)
        compiler += probe

    # Positional parameters preserve the adapters literally. They never enter
    # shell syntax. Keep caches out of the repository copied for each case.
    setup = f"""set -eu
runtime="$PWD/internal/codegen/{lang}/runtime"
slot=slot_{slot}
tag={tag}
/bin/mkdir .trial-other
cd .trial-other
/bin/cp "$runtime/$slot.{extension}" .
while [ "$#" -gt 0 ]; do printf '%s' "$2" > "$1"; shift 2; done
"""
    env = ""
    if lang == "csharp2":
        env = ("export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 DOTNET_NOLOGO=1\n"
               'export DOTNET_CLI_HOME="$HOME" NUGET_PACKAGES="$HOME/.nuget/packages"\n')
    if lang == "goose2":
        env = 'export GOOSE_STDLIB="$(/usr/bin/dirname "$(/usr/bin/realpath "$(command -v goose)")")/stdlib"\n'
    build = ["/bin/sh", "-c", setup + env + compiler, "trial-build"]
    for name, source in assets:
        build.extend([name, source.read_text(encoding="utf-8")])
    for name, text in template_assets + probe_assets:
        build.extend([name, text])
    if hook_native.applies(lang, slot):
        # The brief's slot hook contract, observed under the BASE package (tools/hook_native.py).
        build[2] += hook_native.build_step(lang, slot, '"${runtime%/runtime}"')
        for name, text in hook_native.sources(lang, slot):
            build.extend([name, text])
    head = f'set -eu\ncd .trial-other\nexport slot=slot_{slot} tag={tag}\n' + env
    if slot == P03 and template_driver is not None:
        launch = ["/bin/sh", "-c", head + 'if /usr/bin/python3 -I -c "$1"; then exec ./driver_template < "$SPRINT_BENCH_REQUEST"; fi\n'
                  + f'exec {runner} < "$SPRINT_BENCH_REQUEST"', "trial-launch", _GO2_TEMPLATE_P03_ROUTE]
    elif slot == P03:
        launch = ["/bin/sh", "-c", head + f'exec {runner} < "$SPRINT_BENCH_REQUEST"']
    else:
        # The runner text stays a positional argument; the inner shell appends the tokens.
        build.extend(["line_bridge.py", (root / "tools" / "line_bridge.py").read_text(encoding="utf-8")])
        launch = ["/bin/sh", "-c", head + f'exec /usr/bin/python3 -I line_bridge.py {slot} /bin/sh -c "$1 \\"\\$@\\"" {tag} < "$SPRINT_BENCH_REQUEST"',
                  "trial-launch", runner]
    if hook_go_jvm_cs.applies(lang, slot):
        # The op "registered-slot" request reads the hook observation; every other request is unchanged.
        launch = hook_go_jvm_cs.launch(slot, launch)
    elif hook_scripting.applies(lang, slot):
        launch = hook_scripting.launch(lang, slot, launch)
    if hook_native.applies(lang, slot):
        launch = hook_native.wrap_launch(lang, slot, launch)
    return build, launch
