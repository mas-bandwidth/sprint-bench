"""Trusted parent for the fixed and reliable port cards. Hidden vectors stay in the parent."""
from __future__ import annotations

import hashlib
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

import candidate_wall

ROOT = Path(__file__).resolve().parents[1]
REFEREE = "SPRINT_BENCH_PORT_REFEREE"
BASES = "SPRINT_BENCH_PORT_BASES"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def case_rows(data):
    rows = []
    for line in data.decode().splitlines():
        if not line or line.startswith("#"):
            continue
        request, sep, expected = line.partition(" => ")
        if not sep or not request.strip() or " => " in expected:
            raise ValueError("invalid port vector")
        rows.append((request, expected))
    if not rows:
        raise ValueError("empty port vector file")
    return rows


def private_ledger(root, meta):
    # A revision-specific ledger can coexist with other ports of the same unit.
    path = root / "ledgers" / (meta["cases_sha256"] + ".vec")
    if path.is_file():
        return path
    return root / meta["library"] / "vectors" / (meta["unit"] + ".vec")


def checked_rows(meta, data):
    rows = case_rows(data)
    language = {"port/fixed/go2/atan2": "Go", "port/fixed/zig/atan2": "Zig"}.get(meta["card_id"])
    if language and int(meta["revision"]) >= 2:
        limit = (1 << 63) - 1
        for request, _ in rows:
            fields = request.split()
            if len(fields) != 3 or fields[0] != "atan2" or any(
                not re.fullmatch(r"[+-]?[0-9]+", value)
                or not -limit <= int(value) <= limit for value in fields[1:]
            ):
                raise ValueError(f"{language} atan2 fixture outside declared input domain")
    return rows


def tokens_match(reply, expected):
    got = reply.split()
    want = expected.split()
    if len(got) != len(want):
        return False
    for a, b in zip(got, want):
        if not b.startswith("~"):
            if a != b:
                return False
            continue
        try:
            x = float(a.removeprefix("~"))
            y = float(b[1:])
        except ValueError:
            return False
        if not math.isfinite(x) or not math.isfinite(y) or abs(x-y) > 0.001 * max(1.0, abs(y)):
            return False
    return True


def judge(unit, rows, status, stdout, *, godot_banner=False):
    """Count and validate the complete ordered transcript before comparing any answer."""
    try:
        lines = stdout.decode().splitlines()
    except UnicodeError:
        return "hold", "malformed-output", []
    # The pinned Godot check strips its version banner but leaves its blank separator.
    if godot_banner and lines[:1] == [""]:
        lines = lines[1:]
    got = [s[4:] if s.startswith("GOT ") else "" for s in lines if s == "GOT" or s.startswith("GOT ")]
    trailers = [s for s in lines if s.startswith("TRANSCRIPT ")]
    if len(got) > len(rows) or len(trailers) > 1:
        return "hold", "duplicate-result", []
    if status in (126, 127):
        return "hold", "missing-tool", []
    if status != 0:
        return "hold", "port runner exited " + str(status), []
    if len(got) < len(rows) or not trailers:
        return "hold", "missing-output", []
    if (len(lines) != len(rows) + 1 or lines[-1] != f"TRANSCRIPT {unit}: {len(rows)} lines"):
        return "hold", "malformed-output", []
    wrong = [f"case-{i:04d}" for i, (reply, (_, expected)) in enumerate(zip(got, rows))
             if not tokens_match(reply, expected)]
    if wrong:
        return "red", "mismatch", wrong
    return "green", "", []


def owned_path(meta):
    rel = Path(meta["owned"])
    if rel.is_absolute() or ".." in rel.parts or not rel.parts or ".git" in rel.parts:
        raise ValueError("invalid port module path")
    return rel


def export_base(meta, dest):
    """Verify all files, including the public driver and its inputs, before candidate overlay."""
    from run_card import copy_submission
    root = os.environ.get(BASES)
    if not root:
        raise ValueError(f"pinned port BASE store missing ({BASES})")
    base = Path(root) / meta["base"]
    copy_submission(base, dest)
    lines = []
    for path in sorted(dest.rglob("*"), key=lambda p: p.relative_to(dest).as_posix()):
        if not path.is_file():
            continue
        data = path.read_bytes()
        git_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        mode = "100755" if path.stat().st_mode & 0o111 else "100644"
        lines.append(f"{mode} {git_blob}  {path.relative_to(dest).as_posix()}\n")
    if sha256("".join(lines).encode()) != meta["base_files_sha256"]:
        raise ValueError("exported port BASE files differ from the pinned tree")


def run_phase(meta, base, module, rows, timeout, env, tmp, name, protected):
    from run_card import copy_submission
    unit = meta["unit"]
    tree = tmp / name
    copy_submission(base, tree)
    (tree / owned_path(meta)).write_bytes(module)
    request_path = tmp / (name + "-requests")
    request_path.write_text("".join(request + " => ?\n" for request, _ in rows))
    try:
        result = candidate_wall.run(
            ["/usr/bin/env", "PORT_TRANSCRIPT=1", "/bin/sh", "check.sh", unit, "/request.json"],
            tree, env, timeout, request=request_path, protected=protected, stream_limit=64 << 20)
    except subprocess.TimeoutExpired:
        return "timeout", "port grading time limit", [], None
    except candidate_wall.WallError as exc:
        return "hold", str(exc), [], None
    kind, cause, cases = judge(unit, rows, result.returncode, result.stdout,
                               godot_banner=meta["language"] == "gdscript")
    return kind, cause, cases, result.returncode


def score(meta, candidate, gate_timeout, referee_timeout):
    from run_card import combine, copy_submission, toolchain_env
    out = dict(gate_exit=None, gate="hold", gate_cause="", referee="hold", referee_case="",
               referee_cause="", referee_red_kind=None, referee_diagnostic="", verdict="hold",
               cause="", gate_output="", referee_output="", fail_kind=None, cases=0, case_list=0,
               case_list_sha256="", hook_cases=[])
    try:
        private = os.environ.get(REFEREE)
        if not private:
            raise ValueError(f"private port vectors missing ({REFEREE})")
        private_root = Path(private).resolve(strict=True)
        hidden = private_ledger(private_root, meta).read_bytes()
        if sha256(hidden) != meta["cases_sha256"]:
            raise ValueError("private port case ledger digest mismatch")
        rows = checked_rows(meta, hidden)
        out["cases"] = out["case_list"] = len(rows)
        from hook_cases import Case, case_list_sha256
        scheduled = [Case(f"case-{i:04d}", "ledger", (request + " => ?\n").encode(), {"tokens": expected.split()})
                     for i, (request, expected) in enumerate(rows)]
        out["case_list_sha256"] = case_list_sha256(scheduled)
        with tempfile.TemporaryDirectory(prefix="port-grade-") as td:
            tmp = Path(td)
            base = tmp / "base"
            export_base(meta, base)
            public_rows = checked_rows(meta, (base / "vectors" / (meta["unit"]+".vec")).read_bytes())
            source = tmp / "submission"
            copy_submission(candidate, source)
            module = (source / owned_path(meta)).read_bytes()
            out["submission_module_sha256"] = sha256(module)
            protected = (private_root, base, source, candidate.resolve())
            env = toolchain_env()
            gate, cause, ids, rc = run_phase(meta, base, module, public_rows, gate_timeout, env, tmp, "gate", protected)
            out["gate"] = {"green":"pass","red":"fail"}.get(gate,gate)
            out["gate_cause"] = cause + (" " + ids[0] if ids else "")
            out["gate_exit"] = rc
            ref, cause, ids, _ = run_phase(meta, base, module, rows, referee_timeout, env, tmp, "referee", protected)
            out["referee"] = ref
            out["referee_cause"] = cause
            out["referee_case"] = ids[0] + ": mismatch" if ids else ""
            out["referee_mismatches"] = ids
            out["referee_red_kind"] = "mismatch" if ref == "red" else None
            out["verdict"] = combine(out["gate"], ref)
            if out["verdict"] == "fail":
                out["fail_kind"] = "mismatch" if ref == "red" else "gate-test-failure"
            if out["verdict"] != "pass":
                out["cause"] = (out["gate_cause"] if out["gate"] == out["verdict"] else out["referee_cause"])
    except (OSError, ValueError, KeyError, UnicodeError) as exc:
        out["cause"] = out["referee_cause"] = str(exc)
    return out


def preflight(meta):
    """Check the two operator-provisioned inputs before spending a model attempt."""
    bases = os.environ.get(BASES)
    hidden = os.environ.get(REFEREE)
    if not bases or not (Path(bases) / meta["base"]).is_dir():
        return "pinned port BASE is missing"
    if not hidden:
        return "private port ledger store is missing"
    path = private_ledger(Path(hidden), meta)
    try:
        data = path.read_bytes()
        if sha256(data) != meta["cases_sha256"]:
            return "private port case ledger digest mismatch"
        checked_rows(meta, data)
    except ValueError as exc:
        return str(exc)
    except OSError:
        return "private port case ledger is missing"
    return ""
