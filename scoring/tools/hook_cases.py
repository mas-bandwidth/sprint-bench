"""The one ordered case list of a (language, slot): the ledger's cases, then the scorer's hook cases.

Plan and stage, the staged judge and the parent comparison all call case_list and nothing else.

1. Ledger cases: exactly compare_cases.cases(slot, ledger) in file order, ids case-0000, case-0001, ...
2. Hook cases: the first family module in FAMILIES whose applies(lang, slot) is true supplies
   hook_rows(lang, slot) -> [{"request": {...}, "expected": {...}}]; ids case-hook-0, case-hook-1, ...
   They are part of the scorer (bound by the scorer digest), never written into a ledger.
3. Ledgers are never edited or de-duplicated. A ledger row that names a scorer-owned id
   (any field whose value starts with "case-hook-") is refused: InfrastructureError, a hold.
"""
from __future__ import annotations

import hashlib
import importlib
import json
from pathlib import Path
from typing import NamedTuple

import compare_cases

FAMILIES = ("hook_native", "hook_go_jvm_cs", "hook_scripting", "hook_jvm_gd", "hook_odin_block")
HOOK_PREFIX = "case-hook-"


class Case(NamedTuple):
    id: str
    source: str  # "ledger" | "hook"
    payload: bytes
    expected: dict


def _family(lang: str, slot: str):
    for name in FAMILIES:
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError as exc:
            if exc.name != name:
                raise
            continue
        if module.applies(lang, slot):
            return module
    return None


def _names_hook_id(value) -> bool:
    if isinstance(value, str):
        return value.startswith(HOOK_PREFIX)
    if isinstance(value, dict):
        return any(_names_hook_id(k) or _names_hook_id(v) for k, v in value.items())
    if isinstance(value, list):
        return any(_names_hook_id(v) for v in value)
    return False


def _hook_case(slot: str, index: int, row: dict) -> Case:
    request, expected = row["request"], row["expected"]
    if (set(request) != {"v", "slot", "op", "params", "input"} or request["slot"] != slot
            or request["v"] != 1 or not isinstance(request["op"], str)
            or not isinstance(request["params"], dict) or not isinstance(request["input"], dict)):
        raise compare_cases.InfrastructureError("invalid hook request")
    if not (expected.get("ok") is True and set(expected) == {"ok", "value"} and isinstance(expected["value"], dict)):
        raise compare_cases.InfrastructureError("invalid hook expectation")
    payload = json.dumps(request, separators=(",", ":"), allow_nan=False).encode() + b"\n"
    return Case(f"{HOOK_PREFIX}{index}", "hook", payload, expected)


def case_list(lang: str, slot: str, ledger_path: Path) -> list[Case]:
    ledger_path = Path(ledger_path)
    with ledger_path.open("rb") as source:
        for line in source:
            if line.strip() and _names_hook_id(compare_cases.parse(line)):
                raise compare_cases.InfrastructureError("ledger row names a scorer-owned hook case id")
    cases = [Case(f"case-{index:04d}", "ledger", payload, expected)
             for index, (payload, expected) in enumerate(compare_cases.cases(slot, ledger_path))]
    family = _family(lang, slot)
    if family is not None:
        cases += [_hook_case(slot, index, row) for index, row in enumerate(family.hook_rows(lang, slot))]
    return cases


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def case_list_sha256(cases: list[Case]) -> str:
    text = "".join(f"{c.id}\t{c.source}\t{hashlib.sha256(c.payload).hexdigest()}\t{canonical_json(c.expected)}\n"
                   for c in cases)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
