#!/usr/bin/env python3
"""A candidate wall for a referee that takes one as REFEREE_WRAP: `starwrap.py DIR CMD...` runs CMD with only DIR
(read and write), /usr and the bench SDK (read only) visible, an empty environment and no network (bubblewrap,
--unshare-all). stdin, stdout and stderr pass through. The referee tests it before any candidate runs."""
import os, subprocess, sys
if len(sys.argv) < 3:
    sys.exit("usage: starwrap.py DIR CMD...")
d = os.path.realpath(sys.argv[1])
sdk = os.environ.get("BC_SDK", "")
for sub in ("home", "tmp"):
    os.makedirs(os.path.join(d, sub), exist_ok=True)
cmd = ["/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--cap-drop", "ALL", "--clearenv",
       "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
       "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
if os.path.isdir("/etc/alternatives"):
    cmd += ["--ro-bind", "/etc/alternatives", "/etc/alternatives"]
path = "/usr/bin:/bin"
if sdk and os.path.isdir(sdk):
    cmd += ["--ro-bind", sdk, sdk]
    path = sdk + "/bin:" + path
cmd += ["--bind", d, d, "--chdir", d, "--setenv", "HOME", d + "/home", "--setenv", "TMPDIR", d + "/tmp",
        "--setenv", "PATH", path, "--setenv", "LANG", "C", "--setenv", "GOPROXY", "off", "--setenv", "GOTOOLCHAIN", "local",
        "--setenv", "GOFLAGS", "-mod=vendor", "--"] + sys.argv[2:]
sys.exit(subprocess.run(cmd).returncode)
