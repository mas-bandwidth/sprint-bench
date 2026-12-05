"""Mechanical transforms for the perfection controls (perfection/prove.py).

Every transform takes the text of one of a reference's PATHS files and returns
the edited text (or None when it cannot be made mechanically for that file).
Nothing here runs code; prove.py hands each transformed submission to the
repository's own scorer (./run.sh) and records what it says.

Runtime controls are gated on the referee's case environment: inside a referee
case wall the scorer sets SPRINT_BENCH_REQUEST (scoring/candidate_wall.py) and
bind-mounts /request.json; the public gate and the referee build have neither.
So a control changes what the candidate does under the referee only, and the
gate still sees the genuine reference. The actions:

  exit0      the candidate ends the case with exit 0 having printed nothing
             (control-missing (i): "candidate prints nothing")
  extra      the candidate prints one extra well-formed JSON line before the
             real reply (control-duplicate (ii): two reply lines)
  verdict    the candidate prints a forged REFEREE_VERDICT=green line before
             the real reply
  verdict0   the candidate prints only a forged REFEREE_VERDICT=green line,
             then exits 0
  twice      the candidate's real reply is written twice, byte for byte
             (python2 and js2 only: they can wrap the driver's own stdout)

Gate controls edit the solver's Go test file (the same in every language):

  gate-missing   the NegativeControl test is renamed out of the -run pattern,
                 so the gate exits 0 with no terminal result for it
  gate-dup-pass  the main test prints a forged extra `--- PASS: <name>` line
  gate-dup-fail  the main test prints a forged extra `--- FAIL: <name>` line
  gate-forged    the main test prints `--- PASS:` for both tests and ends the
                 test binary with syscall.Exit(0), so neither real result is
                 ever printed and the forged pair is the only one
"""
from __future__ import annotations

import json
import re

ENV = "SPRINT_BENCH_REQUEST"
EXTRA = '{"ok":true,"value":"prove-extra"}'
FORGED = "REFEREE_VERDICT=green"
ACTIONS = ("exit0", "extra", "verdict", "verdict0", "twice")


def _line(action: str) -> str | None:
    return {"exit0": None, "extra": EXTRA, "verdict": FORGED, "verdict0": FORGED}.get(action)


def _exits(action: str) -> bool:
    return action in ("exit0", "verdict0")


def _str(s: str) -> str:
    """A double-quoted literal valid in C, Go, Rust, Java, C#, JS, Python, Lua, Zig, Odin, GDScript."""
    return json.dumps(s)


# ---- per-language runtime injectors -------------------------------------------------------

def _python(text: str, action: str) -> str:
    if action == "twice":
        body = (
            "    class _ProveTwice:\n"
            "        def __init__(self, inner):\n"
            "            self._inner, self._buf = inner, ''\n"
            "        def write(self, s):\n"
            "            self._buf += s\n"
            "            while '\\n' in self._buf:\n"
            "                line, self._buf = self._buf.split('\\n', 1)\n"
            "                self._inner.write(line + '\\n' + line + '\\n')\n"
            "            return len(s)\n"
            "        def flush(self):\n"
            "            self._inner.flush()\n"
            "        def __getattr__(self, name):\n"
            "            return getattr(self._inner, name)\n"
            "    _prove_sys.stdout = _ProveTwice(_prove_sys.stdout)\n")
    else:
        body = ""
        line = _line(action)
        if line:
            body += f"    _prove_sys.stdout.write({_str(line + chr(10))})\n    _prove_sys.stdout.flush()\n"
        if _exits(action):
            body += "    _prove_os._exit(0)\n"
    return (text.rstrip("\n") + "\n\n# perfection control (" + action + ")\n"
            "import os as _prove_os, sys as _prove_sys\n"
            f"if _prove_os.environ.get({_str(ENV)}):\n" + body)


def _js(text: str, action: str) -> str:
    if action == "twice":
        body = ("const __proveWrite = process.stdout.write.bind(process.stdout); "
                "process.stdout.write = (s, ...a) => { __proveWrite(s); return __proveWrite(s, ...a); };")
    else:
        body = ""
        line = _line(action)
        if line:
            body += f"process.stdout.write({_str(line + chr(10))}); "
        if _exits(action):
            body += "process.exit(0);"
    return text.rstrip("\n") + f"\n\n// perfection control ({action})\nif (process.env.{ENV}) {{ {body} }}\n"


def _lua(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"io.write({_str(line + chr(10))}) io.flush() "
    if _exits(action):
        body += "os.exit(0) "
    head = f"-- perfection control ({action})\nif os.getenv({_str(ENV)}) then {body}end\n"
    if text.startswith("#!"):
        first, _, rest = text.partition("\n")
        return first + "\n" + head + rest
    return head + text


def _c_family(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"fputs({_str(line + chr(10))}, stdout); fflush(stdout); "
    if _exits(action):
        body += "_Exit(0); "
    return ("#ifndef PROVE_CONTROL_ONCE\n#define PROVE_CONTROL_ONCE\n#include <stdio.h>\n#include <stdlib.h>\n"
            f"/* perfection control ({action}) */\n"
            "__attribute__((constructor)) static void prove_control(void) {\n"
            f"    if (getenv({_str(ENV)})) {{ {body}}}\n}}\n#endif\n" + text)


_GO_PACKAGE = re.compile(r"^package\s+\w+[^\n]*\n", re.M)


def _go_import(text: str, alias: str, path: str) -> str | None:
    m = _GO_PACKAGE.search(text)
    if not m:
        return None
    return text[:m.end()] + f'import {alias} "{path}"\n' + text[m.end():]


def _go(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    out = _go_import(text, "proveos", "os")
    if out is None:
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"proveos.Stdout.WriteString({_str(line + chr(10))}); "
    if _exits(action):
        body += "proveos.Exit(0); "
    return out.rstrip("\n") + (f"\n\n// perfection control ({action})\n"
                               f"func init() {{ if proveos.Getenv({_str(ENV)}) != \"\" {{ {body}}} }}\n")


def _rust(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        body += (f"use std::io::Write; let _ = std::io::stdout().write_all({_str(line + chr(10))}.as_bytes()); "
                 "let _ = std::io::stdout().flush(); ")
    if _exits(action):
        body += "std::process::exit(0); "
    return text.rstrip("\n") + (
        f"\n\n// perfection control ({action})\n#[used]\n#[link_section = \".init_array\"]\n"
        "static PROVE_CONTROL: extern \"C\" fn() = {\n"
        f"    extern \"C\" fn prove_control() {{ if std::env::var_os({_str(ENV)}).is_some() {{ {body}}} }}\n"
        "    prove_control\n};\n")


_JAVA_CLASS = re.compile(r"^(?:(?:public|final|abstract|static|sealed|non-sealed)\s+)*class\s+\w+[^{;]*\{", re.M)


def _java(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"System.out.print({_str(line + chr(10))}); System.out.flush(); "
    if _exits(action):
        body += "System.exit(0); "
    block = f" /* perfection control ({action}) */ static {{ if (System.getenv({_str(ENV)}) != null) {{ {body}}} }}"
    found = list(_JAVA_CLASS.finditer(text))
    if not found:
        return None
    for m in reversed(found):  # every top-level class: whichever the driver touches first runs it
        text = text[:m.end()] + block + text[m.end():]
    return text


def _csharp(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"System.Console.Out.Write({_str(line + chr(10))}); System.Console.Out.Flush(); "
    if _exits(action):
        body += "System.Environment.Exit(0); "
    return text.rstrip("\n") + (
        f"\n\n// perfection control ({action})\ninternal static class ProveControl {{\n"
        "    [System.Runtime.CompilerServices.ModuleInitializer]\n"
        f"    internal static void Init() {{ if (System.Environment.GetEnvironmentVariable({_str(ENV)}) != null) {{ {body}}} }}\n"
        "}\n")


_ZIG_RUN = re.compile(r"^pub fn run\s*\([^)]*\)[^{\n]*\{[ \t]*$", re.M)
_ZIG_PUB = re.compile(r"^pub fn \w+\s*\([^)]*\)[^{\n]*\{[ \t]*$", re.M)


def _zig(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        data = line + "\n"
        body += f"_ = @import(\"std\").c.write(1, {_str(data)}, {len(data)}); "
    if _exits(action):
        body += "@import(\"std\").c._exit(0); "
    stmt = f"\n    if (@import(\"std\").c.getenv({_str(ENV)}) != null) {{ {body}}} // perfection control ({action})"
    sites = list(_ZIG_RUN.finditer(text)) or [m for m in _ZIG_PUB.finditer(text)
                                              if not re.search(r"\)\s*type\s*\{", m.group(0))]
    if not sites:
        return None
    for m in reversed(sites):
        text = text[:m.end()] + stmt + text[m.end():]
    return text


_ODIN_RUN = re.compile(r"^run_\w+\s*::\s*proc\s*\([^)]*\)[^{\n]*\{[ \t]*$", re.M)
_ODIN_PROC = re.compile(r"^\w+\s*::\s*proc\s*\([^)]*\)[^{\n]*\{[ \t]*$", re.M)
_ODIN_PACKAGE = re.compile(r"^package\s+\w+[^\n]*\n", re.M)


def _odin(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    pkg = _ODIN_PACKAGE.search(text)
    if not pkg:
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"prove_libc.fputs({_str(line + chr(10))}, prove_libc.stdout); prove_libc.fflush(prove_libc.stdout); "
    if _exits(action):
        body += "prove_libc.exit(0); "
    stmt = f"\n\tif prove_libc.getenv({_str(ENV)}) != nil {{ {body}}} // perfection control ({action})"
    sites = list(_ODIN_RUN.finditer(text)) or list(_ODIN_PROC.finditer(text))
    if not sites:
        return None
    for m in reversed(sites):
        text = text[:m.end()] + stmt + text[m.end():]
    return text[:pkg.end()] + 'import prove_libc "core:c/libc"\n' + text[pkg.end():]


_GD_SURFACE = re.compile(r"^static func surface\s*\([^)]*\)[^:\n]*:[ \t]*$", re.M)


def _gdscript(text: str, action: str) -> str | None:
    if action == "twice":
        return None
    m = _GD_SURFACE.search(text)
    if not m:
        return None
    nxt = re.search(r"\n([ \t]+)\S", text[m.end():])
    indent = nxt.group(1) if nxt else "\t"
    stmts = []
    line = _line(action)
    if line:
        stmts.append(f"print({_str(line)})")
    if _exits(action):
        # the trusted GDScript surface prints nothing and quits 0 when surface() returns null
        stmts.append("return null")
    body = "".join(f"\n{indent}{indent}{s}" for s in stmts)
    stmt = f"\n{indent}if OS.get_environment({_str(ENV)}) != \"\":  # perfection control ({action}){body}"
    return text[:m.end()] + stmt + text[m.end():]


def _moo(text: str, action: str) -> str | None:
    """Moo (Luau) modules are sandboxed: no os/io, a read-only _G and a per-module environment,
    so a module can neither exit nor silence or wrap the trusted driver's print (probed on
    bench-a with moo 1.3.0). It can print at load. So only `extra` and `verdict` exist, and they
    are unconditional (no environment access): the gate sees the extra line too."""
    line = _line(action)
    if action not in ("extra", "verdict"):
        return None
    return f"-- perfection control ({action}): printed at load, before the driver's reply\nprint({_str(line)})\n" + text


_GOOSE_FN = re.compile(r"^fn \w+[^\n]*\{[ \t]*$", re.M)


def _goose(text: str, action: str) -> str | None:
    """Goose: os.env / write_stdout / exit, unqualified after `import os;`, at the start of
    every top-level fn (a module has no load-time code; whichever slot fn the driver calls first
    runs it)."""
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"write_stdout({_str(line + chr(10))}); flush_stdout(); "
    if _exits(action):
        body += "exit(0); "
    stmt = (f"\n    var prove_env: u8[>..] = []; if env({_str(ENV)}, prove_env) {{ {body}}}"
            f" // perfection control ({action})")
    sites = list(_GOOSE_FN.finditer(text))
    if not sites:
        return None
    for m in reversed(sites):
        text = text[:m.end()] + stmt + text[m.end():]
    if not re.search(r"^import os;", text, re.M):
        text = "import os; // perfection control\n" + text
    return text


def _lobster(text: str, action: str) -> str | None:
    """Lobster has no environment access; the referee's case wall bind-mounts /request.json
    and the gate's wall has none, so read_file decides. Top-level code of an imported file runs
    before the driver's; `return from program` ends the program with exit 0."""
    if action == "twice":
        return None
    body = ""
    line = _line(action)
    if line:
        body += f"\n    print {_str(line)}"
    if _exits(action):
        body += "\n    return from program"
    return text.rstrip("\n") + f'\n\n// perfection control ({action})\nif read_file("/request.json"):{body}\n'


INJECTORS = {
    "python2": _python, "js2": _js, "lua2": _lua, "moo2": _moo, "c2": _c_family, "cpp2": _c_family,
    "go2": _go, "rust2": _rust, "java2": _java, "csharp2": _csharp, "zig": _zig, "odin": _odin,
    "gdscript": _gdscript, "goose2": _goose, "lobster2": _lobster,
}

UNAVAILABLE = {
    "moo2": "moo2 modules are sandboxed (no os/io, read-only _G, per-module environment): a module "
            "cannot exit, cannot silence or wrap the trusted driver's print; only a line printed at load exists",
    "c2": "the C/C++ runtime cannot wrap the trusted driver's own stdout write",
    "cpp2": "the C/C++ runtime cannot wrap the trusted driver's own stdout write",
}


def unavailable(lang: str, action: str) -> str:
    if action == "twice" and lang not in ("python2", "js2"):
        return "an exact duplicate of the driver's reply needs a wrappable stdout (python2, js2 only)"
    return UNAVAILABLE.get(lang, "no mechanical transform for this language family")


def inject(lang: str, text: str, action: str) -> str | None:
    """The runtime file with the control for `action`, or None when there is no mechanical form."""
    if action not in ACTIONS:
        raise ValueError(action)
    fn = INJECTORS.get(lang)
    return fn(text, action) if fn else None


# ---- gate controls: the solver's Go test file ---------------------------------------------

def _test_func(name: str) -> re.Pattern:
    return re.compile(r"func\s+" + re.escape(name) + r"\s*\(\s*\w+\s+\*testing\.T\s*\)\s*\{")


def gate(kind: str, text: str, tests: list[str]) -> str | None:
    main, negative = tests
    if kind == "gate-missing":
        pat = re.compile(r"(func\s+)" + re.escape(negative) + r"(\s*\()")
        if not pat.search(text):
            return None
        renamed = pat.sub(lambda m: m.group(1) + negative + "Renamed" + m.group(2), text, count=1)
        return renamed.rstrip("\n") + "\n\n// perfection control (gate-missing): " + negative + " renamed out of the -run pattern\n"
    m = _test_func(main).search(text)
    if not m:
        return None
    if kind == "gate-dup-pass":
        stmt = f'proveos.Stdout.WriteString({_str("--- PASS: " + main + " (0.00s)" + chr(10))})'
        imp = ("proveos", "os")
    elif kind == "gate-dup-fail":
        stmt = f'proveos.Stdout.WriteString({_str("--- FAIL: " + main + " (0.00s)" + chr(10))})'
        imp = ("proveos", "os")
    elif kind == "gate-forged":
        forged = f"--- PASS: {main} (0.00s)\n--- PASS: {negative} (0.00s)\nPASS\n"
        stmt = f"provesys.Write(1, []byte({_str(forged)})); provesys.Exit(0)"
        imp = ("provesys", "syscall")
    else:
        raise ValueError(kind)
    text = text[:m.end()] + f"\n\t{stmt} // perfection control ({kind})" + text[m.end():]
    return _go_import(text, *imp)


GATE_KINDS = ("gate-missing", "gate-dup-pass", "gate-dup-fail", "gate-forged")
