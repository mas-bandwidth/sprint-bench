"""Scorer-owned generator hook cases for the JVM (kotlin, scala) and GDScript families.

The interface is scoring/tools/hook_cases.py: applies(lang, slot) and
hook_rows(lang, slot) -> [{"request": ..., "expected": ...}], ids case-hook-0,
case-hook-1, ... in this list's order. The rows are never written to a ledger.

- kotlin, scala: every card's recipe already runs the tagged generator through
  the solver's hook and calls the emitted, compiled code through the trusted
  comparator (tools/trial_jvm.py), on a second independently compiled
  declaration where the card names one. Those are ledger cases that test
  behaviour, so no hook case is added.
- gdscript t07 (typed carrier): the brief requires a non-nil Carrier with a
  registered table:array TableCodec and a callable Default (table.go). Two
  observations, answered inside the card's normal launch (tools/trial_gd.py):
  0. registered-slot: the slot is in gdscript.Slots, Carry returns a carrier
     and no error, its table:array codec has a Default, and Default gives a
     nonempty expression for Basket's items and slots.
  1. carrier-default-values: Basket's two array members are emitted through
     that Default in their ordinary table module and a fresh Basket is built in
     headless Godot. The reply is each array's LOGICAL contents: storage is the
     slot's choice, so a {count, items} capacity reads as its live prefix and
     unused capacity is ignored. A wrong value is a completed mismatch; an
     expression that does not compile leaves no record (a hold).
"""
from __future__ import annotations

REGISTERED = "registered-slot"
DEFAULTS = "carrier-default-values"
T07 = ("gdscript", "t07-table-fixed-counted-arrays")

# The referee's Basket declaration (scoring/jvm/t07/Basket.schema, the public
# tables/t07pilot/Basket.schema): items [2..4]int32 is born at its minimum
# count (ir.Field.BornCount), slots [3]int16 at its extent; every element zero.
BORN = {"items": 2, "slots": 3}
CARRIER_KEYS = ("registered", "returned_success", "default_callable",
                "items_default_expression", "slots_default_expression")


def applies(lang: str, slot: str) -> bool:
    return (lang, slot) == T07


def _request(slot: str, op: str) -> dict:
    return {"v": 1, "slot": slot, "op": op, "params": {}, "input": {}}


def hook_rows(lang: str, slot: str) -> list[dict]:
    if not applies(lang, slot):
        raise ValueError(f"no hook contract for {lang}/{slot}")
    zeros = {name: {"type": "integer-sequence", "elements": ["0"] * count} for name, count in BORN.items()}
    return [
        {"request": _request(slot, REGISTERED),
         "expected": {"ok": True, "value": dict.fromkeys(CARRIER_KEYS, True)}},
        {"request": _request(slot, DEFAULTS),
         "expected": {"ok": True, "value": zeros}},
    ]
