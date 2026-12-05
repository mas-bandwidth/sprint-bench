#!/usr/bin/env python3
"""Key proxy and spend meter for the perfect-100 solve sweep (copied from the 2026-12-04 flash trial's keyproxy.py,
adapted: two models with their own prices, spend reported per arm, its own port, token and ledger).

Original description: key proxy and spend meter for the trial. It runs on the coordinating machine, holds the provider key in memory only (read from
the environment variable named by --key-env, as nova-secrets exec hands it), and listens on loopback. A bench reaches
it through an ssh reverse forward, so the key never leaves this process: an agent on a bench is given only the
trial's own placeholder token.

  keyproxy.py --port P --token-file F --ledger L --ceiling 75 --upstream https://api.deepseek.com --key-env DEEPSEEK_API_KEY

Every request must carry "Authorization: Bearer <token>" or "Bearer <token>:<label>"; the label (a card id) is
written to the ledger with the call's token counts. Spend is counted at the registry's prices, and once more as an
upper bound that prices every input token as uncached. A call is refused (HTTP 402) when the spend at registry prices
(cached input at the cached price, from the provider's usage record) plus a reserve for the calls in flight would pass
the stop line (--ceiling less --margin), so the ceiling is never passed.
There is no time limit on a call: an attempt is never cut short by this proxy.

GET /bc/spend answers the totals as JSON. The pure parts (prices, usage reading, the stop rule) are tested in
test_trial.py with no sockets.
"""
import argparse, http.client, http.server, json, os, sys, threading, time, urllib.parse

# Registry prices (nova-config model list, 2026-12-04), US dollars per million tokens: (in, out, cached in).
PRICES = {"deepseek-flash": (0.30, 1.20, 0.006), "deepseek-v4-pro": (1.32, 3.96, 0.044)}
# An upper bound for one call in flight: the endpoint's 393,216 output-token maximum (flash $0.47, pro $1.56) plus
# input; the stock harness sends no max_tokens, so the endpoint maximum is the bound.
RESERVES = {"deepseek-flash": 0.50, "deepseek-v4-pro": 1.60}
RESERVE_PER_CALL = max(RESERVES.values())  # charged for a completed call with no usage record


def usage_of(obj):
    """(prompt, cached, completion) token counts from one response object or stream chunk, or None."""
    u = obj.get("usage") if isinstance(obj, dict) else None
    if not isinstance(u, dict):
        return None
    prompt = int(u.get("prompt_tokens") or 0)
    cached = u.get("prompt_cache_hit_tokens")
    if cached is None:
        cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    return prompt, min(int(cached), prompt), int(u.get("completion_tokens") or 0)


def cost(prompt, cached, completion, model="deepseek-flash"):
    """(registry price, upper bound) in dollars. An unknown model is priced at the dearest known prices."""
    pin, pout, pcache = PRICES.get(model) or max(PRICES.values())
    listed = ((prompt - cached) * pin + cached * pcache + completion * pout) / 1e6
    upper = (prompt * pin + completion * pout) / 1e6
    return listed, upper


def may_start(upper_spent, reserved, reserve, ceiling, margin):
    """The stop rule: a new call starts only if every call in flight (their reserves summed in `reserved`), and this
    one (`reserve`), could each cost their reserve without the upper bound passing the stop line."""
    return upper_spent + reserved + reserve <= ceiling - margin


def arm_of(label):
    """The arm a call is charged to: the label's part before the first '/' ("agent-dsflash/c2_c01-foo")."""
    return label.split("/", 1)[0] if label else "-"


def stream_usage(lines):
    """The last usage record among server-sent event lines (bytes), or None."""
    found = None
    for line in lines:
        line = line.strip()
        if line.startswith(b"data:") and b'"usage"' in line:
            try:
                u = usage_of(json.loads(line[5:].strip()))
            except ValueError:
                u = None
            if u:
                found = u
    return found


class State:
    def __init__(self, a, key):
        self.a, self.key, self.lock = a, key, threading.Lock()
        self.listed = self.upper = self.reserved = 0.0
        self.calls = self.in_flight = self.refused = self.unmetered = 0
        self.arms = {}
        self.labels = {}  # label -> [completed calls, last status]
        self.token = open(a.token_file).read().strip()
        self.models = {m for m in a.model.split(",") if m in PRICES}
        if os.path.exists(a.ledger):  # a restarted proxy carries the spend on
            for row in open(a.ledger):
                try:
                    r = json.loads(row)
                except ValueError:
                    continue
                self.listed += r.get("listed", 0); self.upper += r.get("upper", 0); self.calls += 1
                self.charge(r.get("label", "-"), r.get("listed", 0), r.get("upper", 0))
                if "/chat/completions" in r.get("path", ""):
                    self.note(r.get("label", "-"), r.get("status", 0))

    def note(self, label, status):
        n = self.labels.setdefault(label, [0, 0])
        if status:
            n[0] += 1 if status == 200 else 0
            n[1] = status

    def charge(self, label, listed, upper):
        a = self.arms.setdefault(arm_of(label), {"listed": 0.0, "upper": 0.0, "calls": 0})
        a["listed"] += listed; a["upper"] += upper; a["calls"] += 1

    def record(self, label, path, status, u, seconds, model=None, reserve=0.0, sent_model=None):
        row = {"t": round(time.time(), 1), "label": label, "path": path, "status": status, "seconds": round(seconds, 1)}
        if model:
            row["model"] = model
        with self.lock:
            self.in_flight -= 1
            self.reserved = max(0.0, self.reserved - reserve)
            if u:
                row["prompt"], row["cached"], row["completion"] = u
                row["listed"], row["upper"] = cost(*u, model=sent_model or "")
            elif status == 200 and "/chat/completions" in path:
                # a completed call with no usage record is charged the reserve, so an unmetered call can never hide spend
                row["listed"] = row["upper"] = RESERVE_PER_CALL
                row["unmetered"] = True
                self.unmetered += 1
            self.listed += row.get("listed", 0); self.upper += row.get("upper", 0); self.calls += 1
            self.charge(label, row.get("listed", 0), row.get("upper", 0))
            if "/chat/completions" in path:
                self.note(label, status)
            if sent_model:
                row["sent_model"] = sent_model
            with open(self.a.ledger, "a") as f:
                f.write(json.dumps(row) + "\n")


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    state = None

    def log_message(self, *args):
        pass

    def answer(self, status, obj):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def auth(self):
        got = self.headers.get("Authorization", "")
        if not got.startswith("Bearer "):
            return None
        token, _, label = got[7:].partition(":")
        return (label or "-") if token == self.state.token else None

    def do_GET(self):
        s = self.state
        if self.path in ("/bc/spend", "/p100/spend"):
            with s.lock:
                return self.answer(200, {"listed": round(s.listed, 4), "upper": round(s.upper, 4), "calls": s.calls,
                                         "in_flight": s.in_flight, "refused": s.refused, "unmetered": s.unmetered,
                                         "ceiling": s.a.ceiling, "stop_line": s.a.ceiling - s.a.margin,
                                         "arms": {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in s.arms.items()}})
        if self.path.startswith("/p100/calls/"):
            # an attempt's own record: completed chat calls (status 200) and the status of its last call
            want = urllib.parse.unquote(self.path[len("/p100/calls/"):])
            with s.lock:
                n = list(s.labels.get(want, [0, 0]))
            return self.answer(200, {"label": want, "completed": n[0], "last_status": n[1]})
        label = self.auth()
        if label is None:
            return self.answer(401, {"error": "trial token required"})
        if self.path != "/v1/models":
            return self.answer(404, {"error": {"message": "unknown path"}})
        with s.lock:
            s.in_flight += 1
        self.forward("GET", label, None)

    def do_POST(self):
        label = self.auth()
        if label is None:
            return self.answer(401, {"error": "trial token required"})
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        s = self.state
        if self.path.split("?")[0] not in ("/v1/chat/completions", "/chat/completions"):
            return self.answer(404, {"error": {"message": "the trial proxy forwards chat completions only"}})
        try:
            req = json.loads(body)
        except ValueError:
            return self.answer(400, {"error": {"message": "the request is not JSON"}})
        model = req.get("model")
        if model not in s.models:  # the prices are these models': no other is forwarded
            return self.answer(400, {"error": {"message": f"the proxy forwards only {sorted(s.models)}"}})
        reserve = RESERVES[model]
        if req.get("stream"):
            req.setdefault("stream_options", {})["include_usage"] = True
        body = json.dumps(req).encode()
        with s.lock:  # the stop rule and the count of calls in flight change together
            # the sweep's ceiling is on spend at the registry's prices, cached input at its cached price, as the
            # provider's usage record reports it ("listed"); the uncached upper bound is kept beside it in the ledger
            ok = may_start(s.listed, s.reserved, reserve, s.a.ceiling, s.a.margin)
            if ok:
                s.in_flight += 1
                s.reserved += reserve
            else:
                s.refused += 1
        if not ok:
            with s.lock:
                s.note(label, 402)
                with open(s.a.ledger, "a") as f:
                    f.write(json.dumps({"t": round(time.time(), 1), "label": label, "path": self.path, "status": 402}) + "\n")
            return self.answer(402, {"error": {"message": "trial spend ceiling reached; no further calls", "type": "bc_ceiling"}})
        self.forward("POST", label, body, reserve, model)

    def forward(self, method, label, body, reserve=0.0, sent_model=None):
        s = self.state
        t0, status, u, model = time.time(), 0, None, None
        try:
            up = urllib.parse.urlsplit(s.a.upstream)
            conn = http.client.HTTPSConnection(up.netloc)  # no read timeout: a call is never cut short here
            headers = {"Authorization": "Bearer " + s.key, "Accept": self.headers.get("Accept", "*/*")}
            if body is not None:
                headers["Content-Type"] = "application/json"
            conn.request(method, up.path.rstrip("/") + self.path, body=body, headers=headers)
            resp = conn.getresponse()
            status = resp.status
            ctype = resp.getheader("Content-Type", "application/json")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            if "text/event-stream" in ctype:
                self.send_header("Transfer-Encoding", "chunked"); self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                tail = []
                while True:
                    line = resp.readline()
                    if not line:
                        break
                    if b'"usage"' in line:
                        tail.append(line)
                    if model is None and b'"model"' in line:
                        try:
                            model = json.loads(line.strip()[5:].strip()).get("model")
                        except ValueError:
                            pass
                    self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line)); self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n"); self.wfile.flush()
                u = stream_usage(tail)
            else:
                data = resp.read()
                self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
                try:
                    obj = json.loads(data)
                    u, model = usage_of(obj), obj.get("model") if isinstance(obj, dict) and method == "POST" else None
                except ValueError:
                    u = None
            conn.close()
        except (OSError, http.client.HTTPException) as exc:
            if not status:
                try:
                    self.answer(502, {"error": {"message": f"proxy: upstream failed: {type(exc).__name__}"}})
                except OSError:
                    pass
                status = 502
        finally:
            s.record(label, self.path, status, u, time.time() - t0, model, reserve, sent_model)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True); ap.add_argument("--token-file", required=True)
    ap.add_argument("--ledger", required=True); ap.add_argument("--ceiling", type=float, default=75.0)
    ap.add_argument("--margin", type=float, default=5.0); ap.add_argument("--upstream", default="https://api.deepseek.com")
    ap.add_argument("--key-env", default="DEEPSEEK_API_KEY"); ap.add_argument("--detach", action="store_true")
    ap.add_argument("--model", default="deepseek-flash,deepseek-v4-pro"); ap.add_argument("--key-stdin", action="store_true")
    a = ap.parse_args()
    if a.key_stdin:
        key = sys.stdin.readline().strip()
    else:
        # The key arrives in the environment (nova-secrets exec). A process's first environment stays readable to its
        # own login for its whole life, so the proxy proper is a second process started with the key variable removed
        # and the key handed to it on a pipe: it is then in that process's memory only.
        key = os.environ.get(a.key_env, "")
        if not key:
            print("keyproxy: the key variable is unset", file=sys.stderr); return 2
        import subprocess
        env = {k: v for k, v in os.environ.items() if k != a.key_env}
        child = subprocess.Popen([sys.executable, os.path.abspath(__file__), *sys.argv[1:], "--key-stdin"], env=env, stdin=subprocess.PIPE)
        child.stdin.write((key + "\n").encode()); child.stdin.close()
        return child.wait()
    if not key:
        print("keyproxy: no key on stdin", file=sys.stderr); return 2
    Handler.state = State(a, key)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    server.daemon_threads = True
    if a.detach:  # outlive the nova-secrets exec that started it; the key stays in this process's memory
        if os.fork():
            print(f"keyproxy: listening on 127.0.0.1:{a.port}"); return 0
        os.setsid()
        if os.fork():
            os._exit(0)
        null = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(null, fd)
    server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
