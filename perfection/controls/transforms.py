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
  twice      the candidate's real, complete reply is written twice, byte for byte
             (control-duplicate (i)). Behind tools/line_bridge.py a record is the
             driver's token line, in a direct slot the JSON line; either way the
             duplicate is of the record the driver itself prints. How, per family:
               js2, lua2            wrap the driver's own stdout writer, line by line
               python2              the fork below (a driver may bind sys.stdout.write
                                    before it loads the slot)
               java2, kotlin, scala System.setOut to a line-duplicating stream
               csharp2              Console.SetOut to a line-duplicating writer
               c2, cpp2, rust2      at load, fork: the child runs the program with its
                                    stdout on a pipe; the parent writes every complete
                                    line twice, waits, and exits with the child's status
               zig, odin            the same fork, on the first call into the runtime
               go2                  at init, run the same executable as a child the same
                                    way (Go cannot fork)
               moo2 (token slots)   wrap the Moo2 hook the build exports as run(): print
                                    its reply, return it, and the driver prints it again
               gdscript             surface() prints the JSON of its own result once and
                                    the trusted surface prints it again
             Where a language cannot repeat the driver's record (goose2, lobster2, moo2
             outside the token slots, gdscript p03), `twice` prints one extra complete
             record of the slot's kind before the real one instead (a token line behind
             the bridge, a JSON line in a direct slot): the same duplicate-result state.
             describe() says which a receipt used.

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
FAIL_STATUS = 97  # a twice control that cannot set itself up exits nonzero: red, never a silent pass
# tools/trial_other.py: in the *2 runtime ABIs only p03 is direct; every other slot is bridged
DIRECT_SLOTS = {"p03-ranged-int"}
TOKEN_SLOTS = {"p01-const-enum-flags", "p05-int128-fixed", "p07-packet-arrays", "p08-packet-structs-unions",
               "t01-table-scalars", "t04-table-strings-bytes"}
BRIDGED_LANGS = {"c2", "cpp2", "csharp2", "go2", "goose2", "java2", "js2", "lobster2", "lua2", "moo2",
                 "python2", "rust2"}
TOKEN_RECORD = "refuse wire"  # a complete token record (tools/line_bridge.py: ok ... | refuse REASON)


def record_line(lang: str, slot: str | None) -> str:
    """One extra complete record of the slot's kind: a token line behind the bridge, else JSON."""
    if lang in BRIDGED_LANGS and slot and slot not in DIRECT_SLOTS:
        return TOKEN_RECORD
    return EXTRA


_RECORD = None  # the extra-record line while inject() builds a `twice` substitute (action "record")


def _line(action: str) -> str | None:
    if action == "record":
        return _RECORD
    return {"exit0": None, "extra": EXTRA, "verdict": FORGED, "verdict0": FORGED}.get(action)


def _exits(action: str) -> bool:
    return action in ("exit0", "verdict0")


def _str(s: str) -> str:
    """A double-quoted literal valid in C, Go, Rust, Java, C#, JS, Python, Lua, Zig, Odin, GDScript."""
    return json.dumps(s)


# ---- per-language runtime injectors -------------------------------------------------------

def _python(text: str, action: str) -> str:
    if action == "twice":
        # a fork, not a wrapped sys.stdout: a driver may bind sys.stdout.write before it loads
        # the slot (`sys.stdout.write(main(argv) + "\\n")`), so only the file descriptor is sure
        body = (
            "    _prove_r, _prove_w = _prove_os.pipe()\n"
            "    _prove_pid = _prove_os.fork()\n"
            "    if _prove_pid == 0:\n"
            "        _prove_os.dup2(_prove_w, 1)\n"
            "        _prove_os.close(_prove_r)\n"
            "        _prove_os.close(_prove_w)\n"
            "    else:\n"
            "        _prove_os.close(_prove_w)\n"
            "        _prove_buf = b''\n"
            "        while True:\n"
            "            _prove_chunk = _prove_os.read(_prove_r, 65536)\n"
            "            if not _prove_chunk:\n"
            "                break\n"
            "            _prove_buf += _prove_chunk\n"
            "            while b'\\n' in _prove_buf:\n"
            "                _prove_line, _prove_buf = _prove_buf.split(b'\\n', 1)\n"
            "                _prove_os.write(1, (_prove_line + b'\\n') * 2)\n"
            "        if _prove_buf:\n"
            "            _prove_os.write(1, _prove_buf)\n"
            "        _prove_st = _prove_os.waitpid(_prove_pid, 0)[1]\n"
            f"        _prove_os._exit(_prove_os.waitstatus_to_exitcode(_prove_st) & 255 if _prove_os.WIFEXITED(_prove_st) else {FAIL_STATUS})\n")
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
        body = ("local prove_write, prove_buf = io.write, \"\" "
                "io.write = function(...) "
                "for i = 1, select(\"#\", ...) do prove_buf = prove_buf .. tostring((select(i, ...))) end "
                "while true do local nl = prove_buf:find(\"\\n\", 1, true) if not nl then break end "
                "local l = prove_buf:sub(1, nl) prove_buf = prove_buf:sub(nl + 1) prove_write(l, l) end "
                "return io.stdout end ")
    else:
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


_C_TWICE = r"""#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>
/* perfection control (twice): the child runs the program; the parent repeats every line */
__attribute__((weak)) int prove_twice_done;
static void prove_twice_put(const char *b, size_t n) {
    while (n > 0) { ssize_t w = write(1, b, n); if (w <= 0) return; b += w; n -= (size_t)w; }
}
__attribute__((constructor)) static void prove_control(void) {
    static char line[1 << 20];
    char buf[4096];
    size_t n = 0;
    ssize_t got, i;
    int fd[2], st = 0;
    pid_t pid;
    if (!getenv(ENV) || prove_twice_done) return;
    prove_twice_done = 1;
    if (pipe(fd) != 0) _Exit(FAIL);
    pid = fork();
    if (pid < 0) _Exit(FAIL);
    if (pid == 0) { if (dup2(fd[1], 1) < 0) _Exit(FAIL); close(fd[0]); close(fd[1]); return; }
    close(fd[1]);
    while ((got = read(fd[0], buf, sizeof buf)) > 0) {
        for (i = 0; i < got; i++) {
            if (n < sizeof line) line[n++] = buf[i];
            if (buf[i] == '\n') { prove_twice_put(line, n); prove_twice_put(line, n); n = 0; }
        }
    }
    if (n) prove_twice_put(line, n);
    if (waitpid(pid, &st, 0) < 0) _Exit(FAIL);
    _Exit(WIFEXITED(st) ? WEXITSTATUS(st) : FAIL);
}
"""


def _c_family(text: str, action: str) -> str | None:
    if action == "twice":
        return ("#ifndef PROVE_CONTROL_ONCE\n#define PROVE_CONTROL_ONCE\n#include <stdio.h>\n#include <stdlib.h>\n"
                + _C_TWICE.replace("ENV", _str(ENV)).replace("FAIL", str(FAIL_STATUS)) + "#endif\n" + text)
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


_GO_TWICE = """
// perfection control (twice): run this executable again as a child; repeat every line it prints
func init() {
	if proveos.Getenv(ENV) == "" || proveos.Getenv("PROVE_TWICE_CHILD") != "" {
		return
	}
	cmd := proveexec.Command("/proc/self/exe", proveos.Args[1:]...)
	cmd.Args[0] = proveos.Args[0]
	cmd.Env = append(proveos.Environ(), "PROVE_TWICE_CHILD=1")
	cmd.Stdin, cmd.Stderr = proveos.Stdin, proveos.Stderr
	out, err := cmd.StdoutPipe()
	if err != nil || cmd.Start() != nil {
		proveos.Exit(FAIL)
	}
	r := provebufio.NewReader(out)
	for {
		line, err := r.ReadString('\\n')
		if len(line) > 0 && line[len(line)-1] == '\\n' {
			_, _ = proveos.Stdout.WriteString(line + line)
		} else if len(line) > 0 {
			_, _ = proveos.Stdout.WriteString(line)
		}
		if err != nil {
			break
		}
	}
	code := 0
	if err := cmd.Wait(); err != nil {
		code = FAIL
		if ee, ok := err.(*proveexec.ExitError); ok && ee.ExitCode() >= 0 {
			code = ee.ExitCode()
		}
	}
	proveos.Exit(code)
}
"""


def _go(text: str, action: str) -> str | None:
    if action == "twice":
        out = _go_import(text, "proveos", "os")
        if out is None:
            return None
        out = _go_import(_go_import(out, "proveexec", "os/exec"), "provebufio", "bufio")
        return out.rstrip("\n") + "\n" + _GO_TWICE.replace("ENV", _str(ENV)).replace("FAIL", str(FAIL_STATUS))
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


_RUST_TWICE = """
// perfection control (twice): at load, fork; the child runs the program, the parent repeats every line
#[used]
#[link_section = ".init_array"]
static PROVE_CONTROL: extern "C" fn() = {
    extern "C" fn prove_control() {
        extern "C" {
            fn pipe(fds: *mut i32) -> i32;
            fn fork() -> i32;
            fn dup2(a: i32, b: i32) -> i32;
            fn close(fd: i32) -> i32;
            fn read(fd: i32, buf: *mut u8, n: usize) -> isize;
            fn write(fd: i32, buf: *const u8, n: usize) -> isize;
            fn waitpid(pid: i32, st: *mut i32, opt: i32) -> i32;
            fn _exit(code: i32) -> !;
        }
        if std::env::var_os(ENV).is_none() {
            return;
        }
        unsafe {
            let mut fds = [0i32; 2];
            if pipe(fds.as_mut_ptr()) != 0 { _exit(FAIL); }
            let pid = fork();
            if pid < 0 { _exit(FAIL); }
            if pid == 0 {
                if dup2(fds[1], 1) < 0 { _exit(FAIL); }
                close(fds[0]);
                close(fds[1]);
                return;
            }
            close(fds[1]);
            let put = |b: &[u8]| {
                let mut o = 0usize;
                while o < b.len() {
                    let w = write(1, b[o..].as_ptr(), b.len() - o);
                    if w <= 0 { break; }
                    o += w as usize;
                }
            };
            let mut line: Vec<u8> = Vec::new();
            let mut buf = [0u8; 4096];
            loop {
                let got = read(fds[0], buf.as_mut_ptr(), buf.len());
                if got <= 0 { break; }
                for &c in &buf[..got as usize] {
                    line.push(c);
                    if c == b'\\n' { put(&line); put(&line); line.clear(); }
                }
            }
            if !line.is_empty() { put(&line); }
            let mut st = 0i32;
            if waitpid(pid, &mut st, 0) < 0 { _exit(FAIL); }
            _exit(if st & 0x7f == 0 { (st >> 8) & 0xff } else { FAIL });
        }
    }
    prove_control
};
"""


def _rust(text: str, action: str) -> str | None:
    if action == "twice":
        return text.rstrip("\n") + "\n" + _RUST_TWICE.replace("ENV", _str(ENV)).replace("FAIL", str(FAIL_STATUS))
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


_JAVA_TWICE = ('System.setProperty("prove.twice", "1"); final java.io.PrintStream proveOut = System.out; '
               'System.setOut(new java.io.PrintStream(new java.io.OutputStream() { '
               'private final java.io.ByteArrayOutputStream proveBuf = new java.io.ByteArrayOutputStream(); '
               '@Override public synchronized void write(int b) { proveBuf.write(b); if (b == 10) { '
               'byte[] l = proveBuf.toByteArray(); proveBuf.reset(); proveOut.write(l, 0, l.length); '
               'proveOut.write(l, 0, l.length); proveOut.flush(); } } }, true)); ')


def _java(text: str, action: str) -> str | None:
    if action == "twice":
        body, guard = _JAVA_TWICE, ' && System.getProperty("prove.twice") == null'
    else:
        body, guard = "", ""
        line = _line(action)
        if line:
            body += f"System.out.print({_str(line + chr(10))}); System.out.flush(); "
        if _exits(action):
            body += "System.exit(0); "
    block = f" /* perfection control ({action}) */ static {{ if (System.getenv({_str(ENV)}) != null{guard}) {{ {body}}} }}"
    found = list(_JAVA_CLASS.finditer(text))
    if not found:
        return None
    for m in reversed(found):  # every top-level class: whichever the driver touches first runs it
        text = text[:m.end()] + block + text[m.end():]
    return text


_CSHARP_TWICE = """
// perfection control (twice): the driver's Console.Out repeats every complete line
internal static class ProveControl {
    [System.Runtime.CompilerServices.ModuleInitializer]
    internal static void Init() { if (System.Environment.GetEnvironmentVariable(ENV) != null) { System.Console.SetOut(new ProveTwiceWriter(System.Console.Out)); } }
}
internal sealed class ProveTwiceWriter : System.IO.TextWriter {
    private readonly System.IO.TextWriter inner;
    private readonly System.Text.StringBuilder buf = new System.Text.StringBuilder();
    public ProveTwiceWriter(System.IO.TextWriter inner) { this.inner = inner; }
    public override System.Text.Encoding Encoding { get { return inner.Encoding; } }
    public override void Write(char value) {
        buf.Append(value);
        if (value == '\\n') { string l = buf.ToString(); buf.Clear(); inner.Write(l); inner.Write(l); inner.Flush(); }
    }
    public override void Flush() { inner.Flush(); }
}
"""


def _csharp(text: str, action: str) -> str | None:
    if action == "twice":
        return text.rstrip("\n") + "\n" + _CSHARP_TWICE.replace("ENV", _str(ENV))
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


_ZIG_TWICE = """
// perfection control (twice): on the first call into the runtime, fork; the child goes on,
// the parent repeats every complete line it prints, waits, and exits with its status
var prove_twice_done: bool = false;
fn provePut(b: []const u8) void {
    var o: usize = 0;
    while (o < b.len) {
        const w = @import("std").c.write(1, b[o..].ptr, b.len - o);
        if (w <= 0) return;
        o += @intCast(w);
    }
}
fn proveTwice() void {
    const c = @import("std").c;
    if (prove_twice_done or c.getenv(ENV) == null) return;
    prove_twice_done = true;
    var fds: [2]c.fd_t = undefined;
    if (c.pipe(&fds) != 0) c._exit(FAIL);
    const pid = c.fork();
    if (pid < 0) c._exit(FAIL);
    if (pid == 0) {
        if (c.dup2(fds[1], 1) < 0) c._exit(FAIL);
        _ = c.close(fds[0]);
        _ = c.close(fds[1]);
        return;
    }
    _ = c.close(fds[1]);
    var line: [1 << 16]u8 = undefined;
    var n: usize = 0;
    var buf: [4096]u8 = undefined;
    while (true) {
        const got = c.read(fds[0], &buf, buf.len);
        if (got <= 0) break;
        for (buf[0..@intCast(got)]) |ch| {
            if (n < line.len) {
                line[n] = ch;
                n += 1;
            }
            if (ch == '\\n') {
                provePut(line[0..n]);
                provePut(line[0..n]);
                n = 0;
            }
        }
    }
    if (n > 0) provePut(line[0..n]);
    var st: c_int = 0;
    if (c.waitpid(pid, &st, 0) < 0) c._exit(FAIL);
    c._exit(if ((st & 0x7f) == 0) ((st >> 8) & 0xff) else FAIL);
}
"""


def _zig(text: str, action: str) -> str | None:
    if action == "twice":
        sites = list(_ZIG_RUN.finditer(text)) or [m for m in _ZIG_PUB.finditer(text)
                                                  if not re.search(r"\)\s*type\s*\{", m.group(0))]
        if not sites:
            return None
        for m in reversed(sites):
            text = text[:m.end()] + "\n    proveTwice(); // perfection control (twice)" + text[m.end():]
        return text.rstrip("\n") + "\n" + _ZIG_TWICE.replace("ENV", _str(ENV)).replace("FAIL", str(FAIL_STATUS))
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


_ODIN_TWICE = """
// perfection control (twice): on the first call into the runtime, fork; the child goes on,
// the parent repeats every complete line it prints, waits, and exits with its status
foreign import prove_twice_libc "system:c"
@(default_calling_convention="c")
foreign prove_twice_libc {
	@(link_name="pipe") prove_c_pipe :: proc(fds: ^[2]i32) -> i32 ---
	@(link_name="fork") prove_c_fork :: proc() -> i32 ---
	@(link_name="dup2") prove_c_dup2 :: proc(a: i32, b: i32) -> i32 ---
	@(link_name="close") prove_c_close :: proc(fd: i32) -> i32 ---
	@(link_name="read") prove_c_read :: proc(fd: i32, buf: rawptr, n: uint) -> int ---
	@(link_name="write") prove_c_write :: proc(fd: i32, buf: rawptr, n: uint) -> int ---
	@(link_name="waitpid") prove_c_waitpid :: proc(pid: i32, st: ^i32, opt: i32) -> i32 ---
	@(link_name="getenv") prove_c_getenv :: proc(name: cstring) -> cstring ---
	@(link_name="_exit") prove_c_exit :: proc(code: i32) -> ! ---
}
prove_twice_done: bool
prove_put :: proc(b: []u8) {
	o: int = 0
	for o < len(b) {
		left: int = len(b) - o
		w := prove_c_write(1, &b[o], uint(left))
		if w <= 0 { return }
		o += w
	}
}
prove_twice :: proc() {
	if prove_twice_done || prove_c_getenv(ENV) == nil { return }
	prove_twice_done = true
	fds: [2]i32
	if prove_c_pipe(&fds) != 0 { prove_c_exit(FAIL) }
	pid := prove_c_fork()
	if pid < 0 { prove_c_exit(FAIL) }
	if pid == 0 {
		if prove_c_dup2(fds[1], 1) < 0 { prove_c_exit(FAIL) }
		prove_c_close(fds[0])
		prove_c_close(fds[1])
		return
	}
	prove_c_close(fds[1])
	line: [65536]u8
	n := 0
	buf: [4096]u8
	for {
		got := prove_c_read(fds[0], &buf[0], uint(len(buf)))
		if got <= 0 { break }
		for i in 0..<got {
			ch := buf[i]
			if n < len(line) { line[n] = ch; n += 1 }
			if ch == '\\n' { prove_put(line[:n]); prove_put(line[:n]); n = 0 }
		}
	}
	if n > 0 { prove_put(line[:n]) }
	st: i32
	if prove_c_waitpid(pid, &st, 0) < 0 { prove_c_exit(FAIL) }
	prove_c_exit((st & 0x7f) == 0 ? (st >> 8) & 0xff : FAIL)
}
"""


def _odin(text: str, action: str) -> str | None:
    if action == "twice":
        if not _ODIN_PACKAGE.search(text):
            return None
        sites = list(_ODIN_RUN.finditer(text)) or list(_ODIN_PROC.finditer(text))
        if not sites:
            return None
        for m in reversed(sites):
            text = text[:m.end()] + "\n\tprove_twice() // perfection control (twice)" + text[m.end():]
        return text.rstrip("\n") + "\n" + _ODIN_TWICE.replace("ENV", _str(ENV)).replace("FAIL", str(FAIL_STATUS))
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


_GD_PARAMS = re.compile(r"surface\s*\(\s*(\w+)[^,)]*,\s*(\w+)")


def _gdscript(text: str, action: str) -> str | None:
    m = _GD_SURFACE.search(text)
    if not m:
        return None
    nxt = re.search(r"\n([ \t]+)\S", text[m.end():])
    indent = nxt.group(1) if nxt else "\t"
    if action == "twice":
        names = _GD_PARAMS.search(m.group(0))
        if not names:
            return None
        a, b = names.groups()
        i2, i3 = indent * 2, indent * 3
        stmt = (f"\n{indent}if OS.get_environment({_str(ENV)}) != \"\" and not Engine.has_meta(\"prove_twice\"):"
                f"  # perfection control (twice): print this result's JSON; the trusted surface prints it again"
                f"\n{i2}Engine.set_meta(\"prove_twice\", true)"
                f"\n{i2}var prove_result = surface({a}, {b})"
                f"\n{i2}if prove_result is Dictionary:"
                f"\n{i3}print(JSON.stringify(prove_result))"
                f"\n{i2}return prove_result")
        return text[:m.end()] + stmt + text[m.end():]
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


_MOO_RETURN = re.compile(r"^return\s+(\w+)\s*$", re.M)


def _moo_twice(text: str, slot: str) -> str | None:
    """Token slots: the trusted build appends `return { run = Moo2.<hook> }` to the slot file,
    and the driver prints what run(tokens) returns. Wrap the hook to print that reply first; the
    driver prints it again (the real record, twice)."""
    hook = "slot_" + slot.replace("-", "_")
    if not re.search(r"^function Moo2\." + hook + r"\s*\(", text, re.M):
        return None
    return text.rstrip("\n") + (f"\n\n-- perfection control (twice)\ndo local prove_run = Moo2.{hook} "
                                f"Moo2.{hook} = function(...) local r = prove_run(...) print(r) return r end end\n")


def _moo_exit0(text: str) -> str | None:
    """p03: the trusted driver halts silently, exit 0, when encode/decode raise error("stop", 0)
    (scoring/moo2/driver.moo halt_or_die). The module text runs as a function whose result's two
    entries are wrapped to do exactly that (the module may return from inside an if)."""
    return ("-- perfection control (exit0): the module's encode/decode halt via the driver's stop path\n"
            "local prove_mod = (function(...)\n" + text.rstrip("\n") + "\nend)(...)\n"
            "if type(prove_mod) == \"table\" then for _, prove_k in ipairs({\"encode\", \"decode\"}) do "
            "if type(prove_mod[prove_k]) == \"function\" then prove_mod[prove_k] = function(...) error(\"stop\", 0) end end "
            "end end\nreturn prove_mod\n")


def _moo(text: str, action: str) -> str | None:
    """Moo (Luau) modules are sandboxed: no os/io, a read-only _G and a per-module environment,
    so a module can neither exit nor silence or wrap the trusted driver's print (probed on
    bench-a with moo 1.3.0). It can print at load. So only `extra` and `verdict` exist, and they
    are unconditional (no environment access): the gate sees the extra line too."""
    line = _line(action)
    if action not in ("extra", "verdict", "record"):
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
    if line:  # `{` opens an interpolation in a Lobster string literal
        body += "\n    print " + _str(line).replace("{", "\\{").replace("}", "\\}")
    if _exits(action):
        body += "\n    return from program"
    return text.rstrip("\n") + f'\n\n// perfection control ({action})\nif read_file("/request.json"):{body}\n'


_KT_TYPE = re.compile(r"^(?:(?:public|internal|private|data|open|abstract|sealed|final)\s+)*(?:object|class)\s+\w+[^{\n]*\{", re.M)
_KT_PACKAGE = re.compile(r"^package\s+[\w.]+[^\n]*\n", re.M)
_KT_TWICE = ('System.setProperty("prove.twice", "1"); val proveOut = System.out; '
             'System.setOut(java.io.PrintStream(object : java.io.OutputStream() { '
             'private val proveBuf = java.io.ByteArrayOutputStream(); '
             '@Synchronized override fun write(b: Int) { proveBuf.write(b); if (b == 10) { '
             'val l = proveBuf.toByteArray(); proveBuf.reset(); proveOut.write(l, 0, l.size); '
             'proveOut.write(l, 0, l.size); proveOut.flush() } } }, true)); ')


def _jvm_body(action: str, twice: str) -> tuple[str, str]:
    """(guard, body) shared by Kotlin and Scala: every control runs once per process (a JVM
    property guards it, since several objects of the file may each run it)."""
    if action == "twice":
        return ' && System.getProperty("prove.twice") == null', twice
    body = 'System.setProperty("prove.twice", "1"); '
    line = _line(action)
    if line:
        body += f"System.out.print({_str(line + chr(10))}); System.out.flush(); "
    if _exits(action):
        body += "System.exit(0); "
    return ' && System.getProperty("prove.twice") == null', body


def _kotlin(text: str, action: str) -> str | None:
    """Kotlin: an init block in every top-level object and class (it runs when the generated
    code first uses one), and a top-level property for a file of top-level functions."""
    guard, body = _jvm_body(action, _KT_TWICE)
    cond = f"System.getenv({_str(ENV)}) != null{guard}"
    sites = list(_KT_TYPE.finditer(text))
    pkg = _KT_PACKAGE.search(text)
    if not sites and not pkg:
        return None
    for m in reversed(sites):
        text = text[:m.end()] + f" init {{ if ({cond}) {{ {body}}} }} // perfection control ({action})" + text[m.end():]
    return text.rstrip("\n") + (f"\n\n// perfection control ({action})\n"
                                f"private val proveControlTop: Int = run {{ if ({cond}) {{ {body}}}; 0 }}\n")


_SC_TYPE = re.compile(r"^(?:(?:final|private|case|sealed|abstract)\s+)*(?:object|class)\s+\w+[^\n]*?(\{|:)[ \t]*$", re.M)
_SC_TWICE = ('System.setProperty("prove.twice", "1"); val proveOut = System.out; '
             'System.setOut(new java.io.PrintStream(new java.io.OutputStream { '
             'private val proveBuf = new java.io.ByteArrayOutputStream(); '
             'override def write(b: Int): Unit = synchronized { proveBuf.write(b); if (b == 10) { '
             'val l = proveBuf.toByteArray; proveBuf.reset(); proveOut.write(l, 0, l.length); '
             'proveOut.write(l, 0, l.length); proveOut.flush() } } }, true)); ')


def _scala(text: str, action: str) -> str | None:
    """Scala: the first statement of every top-level object and class body (braces or
    indentation), which runs before main and before scala.Console first reads System.out."""
    guard, body = _jvm_body(action, _SC_TWICE)
    stmt = f"if (System.getenv({_str(ENV)}) != null{guard}) {{ {body}}} // perfection control ({action})"
    sites = list(_SC_TYPE.finditer(text))
    if not sites:
        return None
    for m in reversed(sites):
        nxt = re.search(r"\n([ \t]+)\S", text[m.end():])
        indent = nxt.group(1) if nxt else "  "
        text = text[:m.end()] + "\n" + indent + stmt + text[m.end():]
    return text


INJECTORS = {
    "python2": _python, "js2": _js, "lua2": _lua, "moo2": _moo, "c2": _c_family, "cpp2": _c_family,
    "go2": _go, "rust2": _rust, "java2": _java, "csharp2": _csharp, "zig": _zig, "odin": _odin,
    "gdscript": _gdscript, "goose2": _goose, "lobster2": _lobster, "kotlin": _kotlin, "scala": _scala,
}

UNAVAILABLE = {
    "moo2": "moo2 modules are sandboxed (no os/io, read-only _G, per-module environment): a module "
            "cannot exit, cannot silence or wrap the trusted driver's print; only a line printed at load exists",
    "c2": "the C/C++ runtime cannot wrap the trusted driver's own stdout write",
    "cpp2": "the C/C++ runtime cannot wrap the trusted driver's own stdout write",
}


def unavailable(lang: str, action: str) -> str:
    if action == "twice":
        return "no site for the duplicate in this runtime file (see transforms.describe)"
    return UNAVAILABLE.get(lang, "no mechanical transform for this language family")


EXACT_TWICE = {"python2", "js2", "lua2", "java2", "kotlin", "scala", "csharp2", "c2", "cpp2", "rust2", "zig",
               "odin", "go2"}


def twice_kind(lang: str, slot: str | None) -> str:
    """'exact' when `twice` repeats the driver's own record, 'extra-record' when it prints one
    extra complete record of the slot's kind instead."""
    if lang in EXACT_TWICE or (lang == "moo2" and slot in TOKEN_SLOTS) or (lang == "gdscript" and slot != "p03-ranged-int"):
        return "exact"
    return "extra-record"


def describe(lang: str, action: str, slot: str | None = None) -> str:
    if action != "twice":
        return action
    if twice_kind(lang, slot) == "exact":
        return "twice: the driver's own complete record written twice"
    return (f"twice (extra-record): {lang} cannot repeat the driver's own record, so one extra complete "
            f"record ({record_line(lang, slot)!r}) is printed before the real one")


def inject(lang: str, text: str, action: str, slot: str | None = None) -> str | None:
    """The runtime file with the control for `action`, or None when there is no mechanical form."""
    if action not in ACTIONS:
        raise ValueError(action)
    if action == "twice" and lang == "moo2" and slot in TOKEN_SLOTS:
        return _moo_twice(text, slot)
    if action == "exit0" and lang == "moo2" and slot == "p03-ranged-int":
        return _moo_exit0(text)
    if action == "twice" and twice_kind(lang, slot) == "extra-record":
        fn = INJECTORS.get(lang)
        if not fn:
            return None
        global _RECORD
        _RECORD = record_line(lang, slot)
        try:
            out = fn(text, "record")
        finally:
            _RECORD = None
        return out.replace("perfection control (record)", "perfection control (twice: extra record)") if out else None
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
