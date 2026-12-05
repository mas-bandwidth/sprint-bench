"""Referee judge (sprint-bench). Invoke with SLOT LEDGER -- LAUNCHER [ARGS...]."""

import json
import math
import os
import selectors
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LIMIT = 1024 * 1024
TIMEOUT = 15


class InfrastructureError(Exception):
    pass


class CandidateFailure(Exception):
    def __init__(self, reason, actual=None):
        super().__init__(reason)
        self.actual = actual


def report_failure(case_id, reason, expected, actual):
    # Only trusted callers request this after the observation has ended. Never
    # put expectations or candidate output on either public verdict stream.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir="/tmp",
                                     prefix="sprint-cards-diagnostic-", suffix=".json",
                                     delete=False) as report:
        json.dump(dict(case_id=case_id, reason=reason, expected=expected, actual=actual),
                  report, ensure_ascii=True, allow_nan=False)
        report.write("\n")
    print("Coordinator diagnostic: " + report.name, file=sys.stderr)


MISSING, DUPLICATE = "missing-output", "duplicate-result"
# tools/line_bridge.py ends with these statuses when the language driver it ran exited 0
# and printed no record, or more than one. Only a bridged launch may be read this way.
BRIDGE_EXIT = {90: MISSING, 91: DUPLICATE}


def record_state(raw):
    """What a finished case left on stdout, before any comparison.

    MISSING: no record at all (nothing, or only blank lines). DUPLICATE: two or
    more lines that are each a complete record on their own. "": one reply,
    right, wrong or malformed, which is the comparison's business. Neither
    MISSING nor DUPLICATE is a wrong answer: no single completed value was
    given, so the scorer holds the case instead of calling it red.
    """
    lines = [line for line in raw.split(b"\n") if line.strip()]
    if not lines:
        return MISSING
    if len(lines) > 1:
        try:
            if all(isinstance(parse(line), dict) for line in lines):
                return DUPLICATE
        except (ValueError, RecursionError):
            pass
    return ""


def response(raw, limit):
    if len(raw) > limit:
        raise CandidateFailure("output limit", {"size": len(raw)})
    state = record_state(raw)
    if state:
        raise CandidateFailure(state, {"stdout": raw.decode("utf-8", "replace")})
    if not raw.endswith(b"\n") or raw.count(b"\n") != 1:
        raise CandidateFailure("expected one record", {"stdout": raw.decode("utf-8", "replace")})
    try:
        return parse(raw)
    except (ValueError, RecursionError) as exc:
        raise CandidateFailure("invalid response", {"stdout": raw.decode("utf-8", "replace")}) from exc


def parse(raw):
    def fields(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate field")
            result[key] = value
        return result

    def finite(token):
        value = float(token)
        if not math.isfinite(value):
            raise ValueError("nonfinite")
        return value

    return json.loads(raw.decode("utf-8"), object_pairs_hook=fields,
                      parse_constant=finite, parse_float=finite)


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict):
        return actual.keys() == expected.keys() and all(
            same(actual[k], v) for k, v in expected.items())
    if isinstance(actual, list):
        return len(actual) == len(expected) and all(map(same, actual, expected))
    return actual == expected


def cases(slot, path):
    ledger = []
    operations = set()
    with path.open("rb") as source:
        for line in source:
            row = parse(line)
            if row.get("score_ready") is False and row.get("evidence_role") == "smoke_control":
                continue
            if row.get("score_ready") is not True:
                raise InfrastructureError("ledger not approved")
            request, expected = row["request"], row["expected"]
            if (row.get("slot", slot) != slot or request.get("slot") != slot or
                    set(request) != {"v", "slot", "op", "params", "input"} or
                    not same(request["v"], 1) or not isinstance(request["op"], str) or
                    not isinstance(request["params"], dict) or not isinstance(request["input"], dict)):
                raise InfrastructureError("invalid request")
            ok = expected.get("ok")
            if ok is True and set(expected) == {"ok", "value"}:
                pass
            elif ok is False and set(expected) == {"ok", "reason"} and isinstance(expected["reason"], str):
                pass
            else:
                raise InfrastructureError("invalid expectation")
            operations.add((request["op"], ok))
            payload = json.dumps(request, allow_nan=False, separators=(",", ":")).encode() + b"\n"
            if len(payload) > LIMIT:
                raise InfrastructureError("oversize request")
            ledger.append((payload, expected))
    if {ok for _, ok in operations} != {False, True}:
        raise InfrastructureError("missing accept or refusal")
    if slot == "p03-ranged-int" and operations != {
            (op, ok) for op in ("encode", "decode") for ok in (True, False)}:
        raise InfrastructureError("incomplete ranged integer coverage")
    return ledger


def observe(command, request, *, cwd=None, env=None):
    # Inputs and results stay on pipes. The caller supplies the launcher.
    deadline = time.monotonic() + TIMEOUT
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True, cwd=cwd, env=env) as proc:
        try:
            stdout = bytearray()
            size = 0
            remaining = memoryview(request)
            with selectors.DefaultSelector() as events:
                events.register(proc.stdin, selectors.EVENT_WRITE)
                events.register(proc.stdout, selectors.EVENT_READ)
                events.register(proc.stderr, selectors.EVENT_READ)
                while events.get_map():
                    available = events.select(max(0, deadline - time.monotonic()))
                    if not available or time.monotonic() >= deadline:
                        raise CandidateFailure("timeout")
                    for key, _ in available:
                        stream = key.fileobj
                        if stream is proc.stdin:
                            try:
                                sent = os.write(key.fd, remaining[:4096])
                                remaining = remaining[sent:]
                            except BrokenPipeError:
                                remaining = remaining[:0]
                            if not remaining:
                                events.unregister(stream)
                                stream.close()
                            continue
                        chunk = os.read(key.fd, 8192)
                        size += len(chunk)
                        if size > LIMIT:
                            raise CandidateFailure("output limit")
                        if stream is proc.stdout:
                            stdout.extend(chunk)
                        if not chunk:
                            events.unregister(stream)
            status = proc.wait(timeout=max(0, deadline - time.monotonic()))
            if status in (125, 126, 127):
                raise InfrastructureError("launcher unavailable")
            if status != 0:
                raise CandidateFailure("unsuccessful exit", {"exit": status})
            return response(bytes(stdout), LIMIT)
        except subprocess.TimeoutExpired as exc:
            raise CandidateFailure("timeout") from exc
        finally:
            # Also close any helpers left in the launcher's process group.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def main(args):
    diagnose = args[:1] == ["--diagnose"]
    if diagnose:
        args = args[1:]
    if len(args) < 4 or args[2] != "--":
        return 2
    try:
        ledger = cases(args[0], Path(args[1]))
        for index, (request, expected) in enumerate(ledger):
            actual = observe(args[3:], request)
            if not same(actual, expected):
                raise CandidateFailure("mismatch", actual)
    except CandidateFailure as exc:
        if diagnose:
            report_failure(f"case-{index:04d}", str(exc), expected, exc.actual)
        print(f"referee: candidate failed ({exc})")
        return 1
    except (InfrastructureError, OSError, ValueError, KeyError, AttributeError, TypeError, RecursionError):
        print("referee: configuration or launcher failure", file=sys.stderr)
        return 2
    print("referee: passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
