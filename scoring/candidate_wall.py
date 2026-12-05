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


def identity(uid=None, gid=None):
    """Synthetic /etc/passwd and /etc/group text naming only the wall's own uid and gid.

    Some tools look up the current user and stall without an entry (dotnet build waits
    forever verifying workloads). The host's own files are never exposed: the wall sees
    root and one invented account for the uid/gid it runs as, with home /tmp/home."""
    uid = os.getuid() if uid is None else uid
    gid = os.getgid() if gid is None else gid
    users = ['root:x:0:0:root:/root:/usr/sbin/nologin']
    groups = ['root:x:0:']
    if uid != 0:
        users.append(f'bench:x:{uid}:{gid}:bench:/tmp/home:/bin/sh')
    if gid != 0:
        groups.append(f'bench:x:{gid}:')
    return '\n'.join(users) + '\n', '\n'.join(groups) + '\n'


def identity_fds(uid=None, gid=None):
    """Two pipe read ends holding identity(): bwrap reads them for --ro-bind-data.

    The text is far below a pipe's capacity, so each write end is written and
    closed before bwrap starts. The caller passes the read ends to the child
    (pass_fds) and closes them after it has started."""
    fds = []
    try:
        for text in identity(uid, gid):
            r, w = os.pipe()
            fds.append(r)
            with os.fdopen(w, 'wb') as out:
                out.write(text.encode())
    except BaseException:
        for fd in fds:
            os.close(fd)
        raise
    return tuple(fds)


def command(argv, cwd, env, request=None, protected=(), identity_files=None):
    """The bwrap argv for one submitted command.

    identity_files is (passwd_fd, group_fd) from identity_fds(); with it the wall
    has a synthetic /etc/passwd and /etc/group. run() always provides them."""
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
    if env.get('DOTNET_ROOT'):
        # Concurrent first-use dotnet builds share the initial CLI home. Establish the
        # mutex directory before either process can race creating its parents.
        args.extend(['--dir', '/tmp/home/.dotnet/corefx/Runtime/SharedMemory/.dotnet/shm/session1'])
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
                 DOTNET_CLI_TELEMETRY_OPTOUT='1',
                 # HOME is new in every wall, so dotnet takes each run for its first and checks
                 # its workload manifests, which it cannot do offline; it then warns and, with
                 # no passwd entry, stalled. The check says nothing about the submission.
                 DOTNET_SKIP_WORKLOAD_INTEGRITY_CHECK='1')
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
    if identity_files is not None:
        passwd_fd, group_fd = identity_files
        args.extend(['--ro-bind-data', str(passwd_fd), '/etc/passwd',
                     '--ro-bind-data', str(group_fd), '/etc/group'])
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


def run(argv, cwd, env, timeout, request=None, *, protected=(), stream_limit=MAX_STREAM):
    fds = ()
    try:
        fds = identity_fds()
        cmd = command(argv, Path(cwd), env, request, protected, identity_files=fds)
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True, close_fds=True,
                                pass_fds=fds, env={'PATH': '/usr/bin:/bin', 'LANG': 'C'})
    except (OSError, ValueError) as exc:
        raise WallError(str(exc)) from exc
    finally:
        for fd in fds:
            os.close(fd)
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
                    if len(output) > stream_limit + (len(READY) if key.data else 0):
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
