"""Select the complete ledger used for one language and slot."""
import re
from pathlib import Path


def ledger_path(scoring: Path, language: str, slot: str) -> Path:
    if not re.fullmatch(r"[a-z][a-z0-9]*", language) or not re.fullmatch(r"[ptf][0-9]{2}-[a-z0-9-]+", slot):
        raise ValueError("invalid language or slot")
    shared = scoring / "cases" / (slot + ".jsonl")
    override = shared.parent / language / shared.name
    try:
        override.lstat()
    except FileNotFoundError:
        return shared
    return override
