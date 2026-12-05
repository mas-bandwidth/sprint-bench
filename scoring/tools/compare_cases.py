"""Referee judge (sprint-bench). Invoke with SLOT LEDGER -- LAUNCHER [ARGS...]."""

import json
import math
import os
import re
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
# tools/line_bridge.py ends with these statuses to carry the language driver's own ending
# (its docstring lists them). Only a bridged launch may be read this way; in a direct launch
# they are ordinary nonzero exits. The bridge names the driver's true exit status on its own
# last stderr line, written after the driver has gone.
MISSING_TOOL, SIGNAL = "missing-tool", "signal"
OUTPUT_LIMIT = "output-limit"
EXITED_AFTER_REPLY, MALFORMED, BRIDGE_ERROR = "exited-after-reply", "malformed", "bridge-error"
BRIDGE_EXIT = {90: MISSING, 91: DUPLICATE, 92: MISSING_TOOL, 93: SIGNAL, 94: MISSING,
               95: EXITED_AFTER_REPLY, 96: MALFORMED, 97: BRIDGE_ERROR}
BRIDGE_EXITED = re.compile(rb"^line_bridge: driver exited ([0-9]{1,3}) with no record$", re.M)
BRIDGE_REPLIED = re.compile(rb"^line_bridge: driver exited ([0-9]{1,3}) after a reply$", re.M)
BRIDGE_SIGNAL = re.compile(rb"^line_bridge: driver ended on signal ([0-9]{1,3})$", re.M)
BRIDGE_LAST = re.compile(rb"line_bridge: ([^\n]{1,200})\n?\Z")


def bridge_line(stderr):
    """The bridge's own last stderr line ("" when there is none)."""
    found = BRIDGE_LAST.search(stderr[-300:])
    return found.group(1).decode("ascii", "replace") if found else ""


def driver_exit(code_text, via_bridge=False, stderr=b""):
    """The driver's true exit status as text: behind the bridge, the status the bridge
    named on its last line (0 for a reply it found malformed); otherwise the case's own."""
    if not via_bridge or not re.fullmatch(r"9[0-7]", code_text):
        return code_text
    line = bridge_line(stderr)
    for pattern in (BRIDGE_EXITED, BRIDGE_REPLIED):
        found = pattern.fullmatch(("line_bridge: " + line).encode())
        if found:
            return found.group(1).decode()
    if " exited 0 " in f" {line} ":
        return "0"
    return code_text


def exit_state(code_text, via_bridge=False, stderr=b""):
    """Why a build or case did not finish on its own: "" when it did.

    "timeout"; "signal N" (the process was killed: a negative status, or the
    128+N a shell or the wall reports); "missing-tool (exit N)" (125, 126 or
    127: the launcher or a tool could not be started). Behind the line bridge
    the driver's own ending is reported by the bridge's statuses 92 and 93.
    None of these is a wrong answer; the scorer holds them with the cause.
    """
    if code_text == "timeout":
        return "timeout"
    if not re.fullmatch(r"-?[0-9]{1,5}", code_text):
        return "unreadable exit status"
    code = int(code_text)
    if code < 0:
        return f"signal {-code}"
    if 128 < code <= 192:
        return f"signal {code - 128}"
    if code in (125, 126, 127):
        return f"{MISSING_TOOL} (exit {code})"
    if via_bridge and BRIDGE_EXIT.get(code) == MISSING_TOOL:
        return f"{MISSING_TOOL} (the driver's launcher exited 126 or 127)"
    if via_bridge and BRIDGE_EXIT.get(code) == BRIDGE_ERROR:
        return f"{BRIDGE_ERROR} (the line bridge could not translate the request)"
    if via_bridge and code not in BRIDGE_EXIT and code != 0:
        # the bridge itself failed (a crash is its exit 1): the submission was not judged
        return f"{BRIDGE_ERROR} (the line bridge exited {code})"
    if via_bridge and BRIDGE_EXIT.get(code) == SIGNAL:
        found = BRIDGE_SIGNAL.findall(stderr[-200:])
        return "signal " + (found[-1].decode() if found else "unknown")
    return ""


def case_outcome(result, expected, via_bridge=False):
    """One finished case as (kind, detail): ok, wrong, hold or timeout.

    wrong is a completed case only: it ended on its own with one reply that is
    not the expected one (detail "mismatch", or how the reply is malformed),
    or with its own nonzero exit status (detail "exited N"). The detail never
    holds expected or candidate values.
    """
    try:
        code_text = (result / "exit").read_text().strip()
        truncated = (result / "truncated").read_text().strip() == "true"
        stdout = (result / "stdout").read_bytes()
        stderr = (result / "stderr").read_bytes() if (result / "stderr").is_file() else b""
    except FileNotFoundError:
        return "hold", "missing result"
    state = exit_state(code_text, via_bridge, stderr)
    if state == "timeout":
        return "timeout", ""
    if state:
        return "hold", state
    code = int(code_text)
    if via_bridge and code == 94:
        found = BRIDGE_EXITED.findall(stderr[-200:])
        return "hold", f"{MISSING} (exited {found[-1].decode() if found else 'nonzero'})"
    if via_bridge and BRIDGE_EXIT.get(code) in (MISSING, DUPLICATE):
        return "hold", BRIDGE_EXIT[code]
    if via_bridge and code == 95:
        # the driver's own nonzero exit beside a reply: a completed failure, its true status named
        found = BRIDGE_REPLIED.findall(stderr[-300:])
        return "wrong", f"exited {found[-1].decode() if found else 'nonzero'}"
    if via_bridge and code == 96:
        # the driver exited 0 with one reply the bridge could not read: a malformed reply, the
        # same kind the direct reader names "invalid response"
        return "wrong", "invalid response"
    if truncated:
        # an imposed limit, like a time limit: never a wrong answer, a hold with the limit named
        return "hold", OUTPUT_LIMIT
    if code != 0:
        # A process that ended with its own nonzero status and gave NO reply answered nothing:
        # that is missing output, held with the exit status kept. With a reply it is a
        # completed failure.
        if record_state(stdout) == MISSING:
            return "hold", f"{MISSING} (exited {code})"
        return "wrong", f"exited {code}"
    try:
        return ("ok", "") if same(response(stdout, 512 * 1024), expected) else ("wrong", "mismatch")
    except CandidateFailure as exc:
        if str(exc) == "output limit":
            return "hold", OUTPUT_LIMIT
        return ("hold", str(exc)) if str(exc) in (MISSING, DUPLICATE) else ("wrong", str(exc))


HOLD_TEXT = {MISSING: "printed no record", DUPLICATE: "printed more than one record",
             OUTPUT_LIMIT: "passed the scorer's output limit (an imposed limit, never a failure)"}


def suite(rows, results, via_bridge=False, ids=None):
    """The whole run as (verdict, cause, outcomes): green, red, hold or timeout.

    Red needs a complete suite: every case finished on its own and at least one
    is wrong; the cause names the first wrong case. Any case that did not
    finish (killed, a missing tool, no record, more than one record) holds the
    suite, and a case that ran out of time makes it a timeout, whatever the
    other cases did.
    """
    outcomes = []
    for index, (_, expected) in enumerate(rows):
        cid = ids[index] if ids else f"case-{index:04d}"
        outcomes.append((cid, *case_outcome(results / cid, expected, via_bridge)))
    for kind in ("hold", "timeout", "wrong"):
        hit = [(cid, detail) for cid, what, detail in outcomes if what == kind]
        if not hit:
            continue
        cid, detail = hit[0]
        more = sum(1 for _, d in hit if d == detail) - 1
        also = f" and {more} more" if more else ""
        if kind == "hold":
            if detail.startswith(MISSING + " (exited "):
                status = detail[len(MISSING) + 2:-1]
                return "hold", f"{MISSING}: {cid}{also} printed no record and {status}", outcomes
            return "hold", f"{detail}: {cid}{also} " + HOLD_TEXT.get(detail, "did not finish on its own"), outcomes
        if kind == "timeout":
            return "timeout", f"{cid}{also} ran out of time", outcomes
        return "red", f"{cid}: {detail}", outcomes
    return "green", "", outcomes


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
