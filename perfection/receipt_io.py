"""Public receipt projection and private, content-addressed raw receipt storage."""
import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path


SHA256 = re.compile(r"[0-9a-f]{64}")
SHA1 = re.compile(r"[0-9a-f]{40}")
CASE = re.compile(r"case-(?:[0-9]{4,}|hook-(?:0|[1-9][0-9]*))")
STATUS = {"pass", "fail", "hold", "timeout"}
REFEREE = {"green", "red", "hold", "timeout", "not-run"}
RED_KIND = {"not-red", "build", "named-mismatch", "named-malformed", "case-exit", "red-unnamed"}


def text_matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def member(value, allowed):
    if not isinstance(value, str) or value not in allowed:
        raise ValueError("invalid receipt status")
    return value


def statuses(verdict):
    if verdict is None:
        return None
    if not isinstance(verdict, dict):
        raise ValueError("invalid receipt verdict")
    return {key: member(verdict.get(key), allowed) for key, allowed in (
        ("verdict", STATUS), ("gate", STATUS), ("referee", REFEREE))}


def project(card, name, raw, archive_digest, names):
    """Construct a new public object. Only scorer-scheduled IDs may leave the archive."""
    if name not in names or raw.get("receipt") != name:
        raise ValueError("invalid receipt name")
    public = {"receipt": name, "raw_sha256": archive_digest}
    for field in ("card", "slot", "revision", "base", "brief_sha256", "cases_sha256",
                  "pinned_cases_sha256", "case_list_sha256", "scoring_sha256", "panel"):
        trusted = card[field]
        if type(raw.get(field)) is not type(trusted) or raw[field] != trusted:
            raise ValueError("receipt identity does not match card")
        public[field] = trusted
    if public["card"] != card["language"] + "/" + card["feature"]:
        raise ValueError("invalid card publication path")
    if not (type(public["revision"]) is int and public["revision"] > 0
            and re.fullmatch(r"[a-z][a-z0-9]*/[a-z0-9]+(?:-[a-z0-9]+)*", public["card"])
            and re.fullmatch(r"[ptf][0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*", public["slot"])
            and text_matches(SHA1, public["base"])):
        raise ValueError("invalid card identity")
    for field in ("raw_sha256", "brief_sha256", "cases_sha256", "case_list_sha256", "scoring_sha256", "panel"):
        if not text_matches(SHA256, public[field]):
            raise ValueError("invalid receipt digest")
    pin = public["pinned_cases_sha256"]
    if pin != "" and not text_matches(SHA256, pin):
        raise ValueError("invalid case pin")
    reference = raw["reference_sha256"]
    if name == "base-red":
        if reference != "empty" or raw.get("submitted") != {}:
            raise ValueError("invalid BASE submission")
    elif not text_matches(SHA256, reference):
        raise ValueError("invalid reference digest")
    public["reference_sha256"] = reference
    checkout = raw.get("checkout", "")
    if checkout:
        if not text_matches(SHA1, checkout):
            raise ValueError("invalid scorer checkout")
        public["checkout"] = checkout
    public["verdict"] = statuses(raw["verdict"])
    cause = (raw["verdict"] or {}).get("cause")
    if isinstance(cause, str):
        for kind in ("missing-output", "duplicate-result", "terminal results", "gate incomplete"):
            if kind in cause:
                public["reason_kind"] = kind
                break
    for key in ("meets_bar", "matches_bar", "found", "gate_caught_mutant"):
        if key in raw and raw[key] is not None:
            if type(raw[key]) is not bool:
                raise ValueError("invalid receipt boolean")
            public[key] = raw[key]
    if "base_kind" in raw:
        public["base_kind"] = member(raw["base_kind"], {"silent-stub", "red", "other"})
    if "red_kind" in raw:
        public["red_kind"] = member(raw["red_kind"], RED_KIND)
    diagnostics = raw.get("referee_cases", {})
    if not isinstance(diagnostics, dict) or not isinstance(diagnostics.get("cases", []), list):
        raise ValueError("invalid case diagnostics")
    cases = diagnostics.get("cases", [])
    ids = []
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("invalid case diagnostic")
        case_id = case.get("case")
        if not text_matches(CASE, case_id) or case_id not in card["case_ids"]:
            raise ValueError("unscheduled receipt case")
        if case_id not in ids:
            ids.append(case_id)
    public["case_ids"] = ids
    return public


def read_regular(path: Path) -> bytes:
    """Read one regular file through a single descriptor, without following a final symlink."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("receipt source is not a regular file")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            return stream.read()
    finally:
        os.close(fd)


def atomic_json(path: Path, data: bytes):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def encode(value):
    return (json.dumps(value, indent=2) + "\n").encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive_directory(path, root, public):
    path = path.expanduser().resolve()
    for other in (root.resolve(), public.resolve()):
        if path == other or path in other.parents or other in path.parents:
            raise ValueError("private receipt directory must be separate from checkout and publication")
    return path
