"""Write the two C foundation files embedded in the pinned runtime.go."""
import json
from pathlib import Path
import re
import sys

# At the C2 base each constant consists solely of Go string literals joined
# by '+'. Its only interpreted string is a backtick-delimited command in a
# comment. Read them as data; reject an unknown expression at build time.
literal = re.compile(r'`([^`]*)`|"(?:[^"\\]|\\.)*"')


def constant(source, name):
    pos = source.index("const " + name + " = ") + len("const " + name + " = ")
    parts = []
    while True:
        match = literal.match(source, pos)
        if not match:
            raise ValueError("unexpected expression in " + name)
        parts.append(match[1] if match[1] is not None else json.loads(match[0]))
        pos = match.end()
        if source.startswith("\n", pos):
            return "".join(parts)
        if not source.startswith(" + ", pos):
            raise ValueError("unexpected expression after literal in " + name)
        pos += 3


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    for name, filename in (("runtimeHeader", "c2_runtime.h"), ("runtimeSource", "c2_runtime.c")):
        Path(filename).write_text(constant(text, name), encoding="utf-8")
