"""Public receipt projection and private, content-addressed raw receipt storage."""
import hashlib
import json
import os
import platform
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
# A receipt names the kind of machine it was made on, never the machine: these labels and nothing else.
HOSTS = frozenset({"linux-x86_64", "linux-aarch64", "darwin-arm64", "darwin-x86_64"})
_ARCH = {"amd64": "x86_64", "x86_64": "x86_64", "x64": "x86_64", "arm64": "aarch64", "aarch64": "aarch64"}


def neutral_host(label=None):
    """The neutral platform label for a receipt: an allowlisted <os>-<arch>, never a host name."""
    if label is None:
        system = platform.system().lower()
        arch = _ARCH.get(platform.machine().lower(), platform.machine().lower())
        label = f"{system}-{'arm64' if system == 'darwin' and arch == 'aarch64' else arch}"
    if not isinstance(label, str) or label not in HOSTS:
        raise ValueError("receipt host must be a neutral platform label")
    return label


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
    public["host"] = neutral_host(raw.get("host") or "")  # the raw receipt must name one; never computed here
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
    return check_public(public)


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


# ---- what a committed public receipt may hold ----------------------------------------------
# pass, fail, hold or timeout with the gate and referee statuses; the failure kind; case IDs;
# digests; the card's identity; a neutral platform label. Never raw grader output, expected
# values, diffs, source lines, paths, times or a machine's name.
REASON_KIND = {"missing-output", "duplicate-result", "terminal results", "gate incomplete"}
BASE_KIND = {"silent-stub", "red", "other"}
DIGESTS = ("raw_sha256", "brief_sha256", "cases_sha256", "case_list_sha256", "scoring_sha256", "panel")
BOOLEANS = ("meets_bar", "matches_bar", "found", "gate_caught_mutant")
PUBLIC_KEYS = frozenset({"receipt", "card", "slot", "revision", "base", "pinned_cases_sha256", "reference_sha256",
                         "checkout", "host", "verdict", "gate", "referee", "reason_kind", "red_kind", "base_kind",
                         "case_ids", "mutants", *DIGESTS, *BOOLEANS})
RECEIPT_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CARD = re.compile(r"[a-z][a-z0-9]*/[a-z0-9]+(?:-[a-z0-9]+)*")
SLOT = re.compile(r"[ptf][0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*")


def _verdict_ok(v):
    if v is None or (isinstance(v, str) and v in STATUS):
        return True
    return (isinstance(v, dict) and set(v) <= {"verdict", "gate", "referee"}
            and all(v[k] in (REFEREE if k == "referee" else STATUS) for k in v))


def _outcome_ok(entry, top):
    allowed = {"verdict", "gate", "referee", "reason_kind", "red_kind", "case_ids"}
    if not isinstance(entry, dict) or not set(entry) <= (PUBLIC_KEYS if top else allowed):
        return False
    return (_verdict_ok(entry.get("verdict"))
            and entry.get("gate", "pass") in STATUS and entry.get("referee", "green") in REFEREE
            and entry.get("reason_kind", "missing-output") in REASON_KIND
            and entry.get("red_kind", "not-red") in RED_KIND
            and isinstance(entry.get("case_ids", []), list)
            and all(text_matches(CASE, c) for c in entry.get("case_ids", [])))


def check_public(receipt):
    """Raise ValueError unless a public receipt holds only the safe fields, each of its safe form."""
    if not _outcome_ok(receipt, top=True):
        raise ValueError("public receipt holds a field or value outside the allowlist")
    checks = [
        text_matches(RECEIPT_NAME, receipt.get("receipt", "x")),
        text_matches(CARD, receipt.get("card", "a/b")),
        text_matches(SLOT, receipt.get("slot", "p00-x")),
        type(receipt.get("revision", 1)) is int,
        text_matches(SHA1, receipt.get("base", "0" * 40)),
        text_matches(SHA1, receipt.get("checkout", "0" * 40)),
        receipt.get("pinned_cases_sha256", "") == "" or text_matches(SHA256, receipt["pinned_cases_sha256"]),
        receipt.get("reference_sha256", "empty") == "empty" or text_matches(SHA256, receipt["reference_sha256"]),
        receipt.get("host", "linux-x86_64") in HOSTS,
        receipt.get("base_kind", "red") in BASE_KIND,
        all(text_matches(SHA256, receipt[k]) for k in DIGESTS if k in receipt),
        all(type(receipt[k]) is bool for k in BOOLEANS if k in receipt),
        all(_outcome_ok(m, top=False) for m in receipt.get("mutants", [])) and isinstance(receipt.get("mutants", []), list),
    ]
    if not all(checks):
        raise ValueError("public receipt holds a field or value outside the allowlist")
    return receipt


def _case_ids(raw):
    found = []
    def add(value):
        if text_matches(CASE, value) and value not in found:
            found.append(value)
    cases = raw.get("referee_cases")
    for case in (cases.get("cases", []) if isinstance(cases, dict) else []):
        add(case.get("case") if isinstance(case, dict) else None)
    named = raw.get("named_case")
    add(named.get("case") if isinstance(named, dict) else None)
    for case in raw.get("named_cases", []) if isinstance(raw.get("named_cases"), list) else []:
        add(case.get("case") if isinstance(case, dict) else None)
    verdict = raw.get("verdict")
    if isinstance(verdict, dict):
        add(verdict.get("referee_case"))
    return found


def _outcome(raw):
    out = {}
    verdict = raw.get("verdict")
    if isinstance(verdict, dict):
        out["verdict"] = {k: verdict[k] for k in ("verdict", "gate", "referee")
                          if verdict.get(k) in (REFEREE if k == "referee" else STATUS)}
        cause = verdict.get("cause")
    else:
        if verdict is None or verdict in STATUS:
            out["verdict"] = verdict
        cause = None
    for key, allowed in (("gate", STATUS), ("referee", REFEREE), ("red_kind", RED_KIND)):
        if raw.get(key) in allowed:
            out[key] = raw[key]
    if isinstance(cause, str):
        kind = next((k for k in ("missing-output", "duplicate-result", "terminal results", "gate incomplete")
                     if k in cause), None)
        if kind:
            out["reason_kind"] = kind
    ids = _case_ids(raw)
    if ids:
        out["case_ids"] = ids
    return out


def legacy_projection(raw, original: bytes):
    """The public form of a receipt written before the raw archive existed: safe fields only.
    raw_sha256 binds it to the original bytes, which are kept privately and never published."""
    public = {"raw_sha256": digest(original)}
    for key in ("receipt", "card", "slot", "revision", "base", "brief_sha256", "cases_sha256",
                "pinned_cases_sha256", "case_list_sha256", "scoring_sha256", "panel", "reference_sha256", "checkout"):
        if key in raw and not (key == "checkout" and raw[key] == ""):
            public[key] = raw[key]
    if "host" in raw:
        public["host"] = "linux-x86_64"  # every proof host of these receipts is a Linux x86_64 bench
    public.update(_outcome(raw))
    if "base_kind" in raw and raw["base_kind"] in BASE_KIND:
        public["base_kind"] = raw["base_kind"]
    for key in BOOLEANS:
        if type(raw.get(key)) is bool:
            public[key] = raw[key]
    if isinstance(raw.get("mutants"), list):
        public["mutants"] = [_outcome(m) for m in raw["mutants"] if isinstance(m, dict)]
    return check_public(public)
