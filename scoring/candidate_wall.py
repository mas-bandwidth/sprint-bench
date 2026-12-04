"""Execute submitted code in a Linux mount, PID and network namespace."""
from __future__ import annotations

import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import time

MAX_STREAM = 1 << 20
ROOT = Path(__file__).resolve().parents[1]
READY = b"sprint-bench: namespace ready\n"


class WallError(RuntimeError):
    """The coordinator could not establish or observe the required execution boundary."""


def overlaps(a, b):
    return a.is_relative_to(b) or b.is_relative_to(a)


def command(argv, cwd, env, request=None, protected=()):
    binary = Path('/usr/bin/bwrap')
    if sys.platform != 'linux' or not binary.is_file():
        raise WallError('Linux with /usr/bin/bwrap is required to score submitted code')
    if cwd.is_symlink():
        raise WallError('indirect candidate workspace')
    cwd = cwd.resolve(strict=True)
    if not cwd.is_dir() or any(overlaps(cwd, path) for path in (ROOT, *protected)):
        raise WallError('candidate workspace overlaps the benchmark')
    args = [str(binary), '--unshare-all', '--die-with-parent', '--new-session',
            '--cap-drop', 'ALL', '--clearenv', '--proc', '/proc', '--dev', '/dev',
            '--tmpfs', '/tmp', '--dir', '/tmp/home']
    roots = []

    def bind(source, target):
        real = source.resolve(strict=True)
        if any(overlaps(real, p) for p in (ROOT, cwd, *protected)):
            raise WallError('toolchain mount overlaps benchmark or candidate')
        args.extend(['--ro-bind', str(real), str(target)])
        roots.append(target)

    for name in ('/usr', '/bin', '/sbin', '/lib', '/lib64', '/etc/alternatives', '/etc/ld.so.cache'):
        p = Path(name)
        if p.is_symlink():
            args.extend(['--symlink', os.readlink(p), name])
        elif p.exists():
            bind(p, p)

    # An operator may expose dedicated, read-only tool installations outside /usr.
    for name in filter(None, env.get('SPRINT_BENCH_TOOLCHAINS', '').split(os.pathsep)):
        p = Path(name)
        if (not p.is_absolute() or p != p.resolve(strict=True) or len(p.parts) < 3 or
                not p.is_dir() or overlaps(p, Path('/tmp')) or overlaps(p, Path('/proc')) or
                overlaps(p, Path('/dev')) or p in (Path.home(), Path.cwd())):
            raise WallError('expected a dedicated tool installation: ' + name)
        if not any(p.is_relative_to(root) for root in roots):
            bind(p, p)
    paths = [p for p in env.get('PATH', '').split(os.pathsep)
             if Path(p).is_absolute() and any(Path(p).is_relative_to(r) for r in roots)]
    clean = dict(PATH=os.pathsep.join(dict.fromkeys(paths + ['/usr/local/bin', '/usr/bin', '/bin'])),
                 LANG='C.UTF-8', HOME='/tmp/home', TMPDIR='/tmp', GOPROXY='off',
                 GOSUMDB='off', GOTOOLCHAIN='local', COURSIER_MODE='offline',
                 DOTNET_CLI_TELEMETRY_OPTOUT='1')
    for key in ('JAVA_HOME', 'JUNIT_CONSOLE', 'GODOT', 'GOOSE', 'GOOSE_STDLIB', 'LOBSTER', 'DOTNET_ROOT', 'GOROOT'):
        if env.get(key) and any(Path(env[key]).is_relative_to(r) for r in roots):
            clean[key] = env[key]
    cache = env.get('COURSIER_CACHE')
    if cache and Path(cache).is_dir():
        cache = Path(cache).resolve(strict=True)
        if len(cache.parts) < 3 or cache in (Path.home(), Path.cwd()):
            raise WallError('expected a dedicated Scala cache')
        bind(cache, Path('/scala-cache'))
        clean['COURSIER_CACHE'] = '/scala-cache'
    args.extend(['--bind', str(cwd), '/work', '--chdir', '/work'])
    if request is not None:
        if request.is_symlink() or not request.is_file():
            raise WallError('missing trusted request')
        args.extend(['--ro-bind', str(request.resolve()), '/request.json'])
        clean['SPRINT_BENCH_REQUEST'] = '/request.json'
    for key, value in clean.items():
        args.extend(['--setenv', key, value])
    # The coordinator strips this first line. It distinguishes bwrap setup errors
    # from a nonzero status returned after the sandboxed command actually started.
    return args + ['--', '/bin/sh', '-c',
                   'printf "%s\\n" "sprint-bench: namespace ready" >&2; exec "$@"',
                   'bench-wall', *argv]


def run(argv, cwd, env, timeout, request=None, *, protected=()):
    try:
        cmd = command(argv, Path(cwd), env, request, protected)
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True, close_fds=True,
                                env={'PATH': '/usr/bin:/bin', 'LANG': 'C'})
    except (OSError, ValueError) as exc:
        raise WallError(str(exc)) from exc
    deadline = None if timeout is None else time.monotonic() + timeout
    streams = [bytearray(), bytearray()]
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ, 0)
            sel.register(proc.stderr, selectors.EVENT_READ, 1)
            while sel.get_map():
                left = None if deadline is None else deadline - time.monotonic()
                if left is not None and left <= 0:
                    raise subprocess.TimeoutExpired(argv, timeout)
                for key, _ in sel.select(left):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        sel.unregister(key.fd)
                        continue
                    output = streams[key.data]
                    output.extend(chunk)
                    if len(output) > MAX_STREAM + (len(READY) if key.data else 0):
                        raise WallError('candidate output exceeded the capture limit')
            left = None if deadline is None else max(0, deadline - time.monotonic())
            rc = proc.wait(timeout=left)
    finally:
        # bwrap owns the PID namespace. Killing its supervisor also tears down
        # descendants that changed process groups or closed their output streams.
        if proc.returncode is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        proc.wait()
        proc.stdout.close()
        proc.stderr.close()
    stdout, stderr = map(bytes, streams)
    if not stderr.startswith(READY):
        raise WallError('sandbox setup failed: ' + stderr[:300].decode(errors='replace'))
    return subprocess.CompletedProcess(argv, rc, stdout, stderr[len(READY):])
