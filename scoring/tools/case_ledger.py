"""Select the complete ledger used for one language and slot."""
import hashlib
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


def card_meta(cards: Path, language: str, slot: str) -> dict:
    """Front matter of the one card of this language and slot ({} when there is none)."""
    for path in sorted((cards / language).glob("*.md")):
        front = path.read_bytes()[4:].split(b"\n---\n", 1)[0].decode("utf-8")
        meta = dict(line.split(": ", 1) for line in front.splitlines() if ": " in line)
        if meta.get("slot") == slot:
            return meta
    return {}


def pin_problem(cards: Path, scoring: Path, language: str, slot: str) -> str:
    """"" when the ledger that would be used is the one the card requires, else why not.

    A card whose suite was revised names its ledger's SHA-256 in its front matter
    (`cases_sha256:`). The selector falls back to the slot-wide ledger when a
    language's own file is absent, so without this check a revised card whose
    file is missing would be graded, silently, on the old shared suite. A
    language's own ledger with no declared digest is refused for the same reason.
    """
    meta = card_meta(cards, language, slot)
    want = meta.get("cases_sha256", "").strip()
    shared = scoring / "cases" / (slot + ".jsonl")
    chosen = ledger_path(scoring, language, slot)
    if not want:
        if chosen != shared:
            return (f"case ledger not pinned: {language}/{slot} has its own ledger but its card "
                    "declares no cases_sha256")
        return ""
    if not re.fullmatch(r"[0-9a-f]{64}", want):
        return f"case ledger digest mismatch: the card's cases_sha256 is not a SHA-256 ({language}/{slot})"
    try:
        have = hashlib.sha256(chosen.read_bytes()).hexdigest()
    except OSError:
        return f"missing case ledger: {language}/{slot} requires {want[:12]}… and no ledger can be read"
    if have == want:
        return ""
    if chosen == shared:
        return (f"missing case ledger: {language}/{slot} revision {meta.get('revision', '1')} requires "
                f"cases/{language}/{slot}.jsonl ({want[:12]}…); it is absent and the shared ledger is another suite")
    return (f"case ledger digest mismatch: {language}/{slot} requires {want[:12]}… and "
            f"cases/{language}/{slot}.jsonl is {have[:12]}…")
