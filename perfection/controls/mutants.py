"""Mechanical mutants of a reference's implementation file (perfection/prove.py, bar item 1).

A mutant is one small textual edit on one line of the runtime (or generator)
file, never the test file: swap a refusal token for another of the slot's
tokens, flip a comparison, flip an equality, or move an integer constant by
one. candidates() lists them in a deterministic order that interleaves the
operators and spreads each operator's sites across the file, so the first
dozen tried cover different parts of the implementation.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

COMMENT_PREFIXES = ("//", "#", "--", "/*", "*", ";")
DOUBLE = re.compile(r'"(?:\\.|[^"\\\n])*"')
SINGLE_ANY = re.compile(r"'(?:\\.|[^'\\\n])*'")
SINGLE_CHAR = re.compile(r"'(?:\\.|[^'\\\n]){1,4}'")
# languages whose single quotes delimit strings; elsewhere they are char literals or lifetimes
SINGLE_IS_STRING = {"python2", "js2", "lua2", "moo2", "gdscript"}

COMPARE = [  # (pattern, replacement); spaces on both sides, so generics and arrows are never touched
    (re.compile(r"(?<=\s)<=(?=\s)"), "<"),
    (re.compile(r"(?<=\s)>=(?=\s)"), ">"),
    (re.compile(r"(?<=\s)<(?=\s)"), "<="),
    (re.compile(r"(?<=\s)>(?=\s)"), ">="),
]
EQUALITY = [
    (re.compile(r"(?<![=!<>])==(?!=)"), "!="),
    (re.compile(r"!=(?!=)"), "=="),
    (re.compile(r"~="), "=="),
]
INTEGER = re.compile(r"(?<![\w.])(0x[0-9A-Fa-f]+|\d+)(?![\w.])")


@dataclass(frozen=True)
class Mutation:
    op: str
    line: int          # 1-based
    before: str        # the whole original line, stripped
    after: str         # the whole mutated line, stripped
    start: int         # offset of the edit within the line
    old: str
    new: str

    def diff(self) -> str:
        return f"line {self.line}: {self.before[:160]} -> {self.after[:160]}"

    def apply(self, text: str) -> str:
        lines = text.split("\n")
        raw = lines[self.line - 1]
        assert raw[self.start:self.start + len(self.old)] == self.old
        lines[self.line - 1] = raw[:self.start] + self.new + raw[self.start + len(self.old):]
        return "\n".join(lines)


def _strings(line: str, lang: str):
    spans = [m.span() for m in DOUBLE.finditer(line)]
    single = SINGLE_ANY if lang in SINGLE_IS_STRING else SINGLE_CHAR
    spans += [m.span() for m in single.finditer(line) if not any(a <= m.start() < b for a, b in spans)]
    return spans


def _inside(pos: int, spans) -> bool:
    return any(a <= pos < b for a, b in spans)


def _is_code(line: str) -> bool:
    s = line.strip()
    return bool(s) and not s.startswith(COMMENT_PREFIXES) and not s.startswith(("import ", "package ", "use ", "from "))


def _spread(items: list, limit: int) -> list:
    """Up to `limit` items evenly spaced through a list in file order."""
    if len(items) <= limit:
        return items
    step = len(items) / limit
    return [items[int(i * step)] for i in range(limit)]


def candidates(text: str, lang: str, reasons: list[str], per_op: int = 8) -> list[Mutation]:
    lines = text.split("\n")
    swaps, compares, equals, ints = [], [], [], []
    tokens = sorted(set(reasons))
    for n, raw in enumerate(lines, 1):
        if not _is_code(raw):
            continue
        spans = _strings(raw, lang)

        def mk(op, start, old, new):
            after = raw[:start] + new + raw[start + len(old):]
            return Mutation(op, n, raw.strip(), after.strip(), start, old, new)

        for a, b in spans:
            body = raw[a + 1:b - 1]
            if body in tokens and len(tokens) > 1:
                other = tokens[(tokens.index(body) + 1) % len(tokens)]
                swaps.append(mk("swap-refusal-token", a + 1, body, other))
            elif body in tokens:
                swaps.append(mk("swap-refusal-token", a + 1, body, body + "_mutant"))
        for pat, rep in COMPARE:
            for m in pat.finditer(raw):
                if not _inside(m.start(), spans):
                    compares.append(mk("flip-comparison", m.start(), m.group(0), rep))
        for pat, rep in EQUALITY:
            for m in pat.finditer(raw):
                if not _inside(m.start(), spans):
                    equals.append(mk("flip-equality", m.start(), m.group(0), rep))
        for m in INTEGER.finditer(raw):
            if _inside(m.start(), spans):
                continue
            tok = m.group(1)
            value = int(tok, 16) if tok.lower().startswith("0x") else int(tok)
            new = hex(value + 1) if tok.lower().startswith("0x") else str(value + 1)
            ints.append(mk("off-by-one-constant", m.start(), tok, new))
    pools = [_spread(p, per_op) for p in (swaps, compares, equals, ints)]
    out, seen = [], set()
    for i in range(max((len(p) for p in pools), default=0)):
        for pool in pools:
            if i < len(pool):
                key = (pool[i].line, pool[i].start, pool[i].new)
                if key not in seen:
                    seen.add(key)
                    out.append(pool[i])
    return out
