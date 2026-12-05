"""Materialize the lua2 runtime using the pinned BASE buildRuntime splice."""
from pathlib import Path
import sys

runtime = Path(sys.argv[1])
source = (runtime.parent / "runtime.go").read_text()
_, start, tail = source.partition("const runtimeLua = " + chr(96))
chunk, end, _ = tail.partition(chr(96))
if not start or not end:
    raise ValueError("unsupported lua2 runtime declaration")
prefix, marker, suffix = chunk.rpartition("return M")
if not marker:
    raise ValueError("lua2 runtime has no module return")
fragments = "".join(path.read_text() + "\n" for path in sorted(runtime.glob("*.lua")))
Path("foundation.lua").write_text(prefix + fragments + marker + suffix)
