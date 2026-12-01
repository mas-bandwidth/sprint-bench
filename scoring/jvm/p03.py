"""Create the public schema unit and native call site for the p03 trial."""
import re
import json

from compare_cases import parse


def prepare(ledger, path):
    pairs = set()
    for request_bytes, _expected in ledger:
        request = parse(request_bytes)
        bounds = request["params"]
        if set(bounds) != {"min", "max"}:
            raise ValueError("expected integer bounds")
        for value in bounds.values():
            if not isinstance(value, str) or not re.fullmatch(r"(0|-?[1-9][0-9]*)", value):
                raise ValueError("invalid integer")
        low, high = int(bounds["min"]), int(bounds["max"])
        if not -(1 << 63) <= low <= high < (1 << 63):
            raise ValueError("unsupported bounds")
        pairs.add((low, high))
    (path / "bounds.json").write_text(json.dumps([[str(lo), str(hi)] for lo, hi in sorted(pairs)]))
