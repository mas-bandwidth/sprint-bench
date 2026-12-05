"""Public transport for native trial drivers: native result to JSON.

The native driver prints one line, "ok BITS HEX" or "refuse REASON". This bridge keeps the
scorer's record contract (tools/compare_cases.py) intact rather than deciding it:
- the driver's own nonzero exit is passed on with whatever it printed (a reply beside it is a
  completed failure, no reply is missing output), and a signal as 128+N;
- no line at all is passed on as no record (missing-output);
- two or more lines that are each a complete reply are passed on as that many records
  (duplicate-result), never as a crash of this bridge;
- one line it cannot read becomes one line the scorer reads as an invalid response.
"""
import json
import os
import subprocess
import sys

req = json.load(sys.stdin)
p = req['params']
payload = req['input']['bytes']
args = [req['op'], p['layout'], p['max'], payload]
env = dict(os.environ, P06_OP=args[0], P06_LAYOUT=args[1], P06_MAX=args[2],
           P06_HEX=payload, P06_HEX_TAIL="")
if os.environ.get("P06_ZIG_SPLIT") == "1":
    # A 65535-byte packet's hex exceeds Linux's per-argument limit.
    env["P06_HEX"], env["P06_HEX_TAIL"] = payload[:65536], payload[65536:]
    args = []
proc = subprocess.run([sys.argv[1], *args], stdout=subprocess.PIPE, env=env)
if proc.returncode:
    sys.stdout.buffer.write(proc.stdout)
    sys.stdout.flush()
    sys.exit(128 - proc.returncode if proc.returncode < 0 else proc.returncode)


def record(line):
    tag, sep, value = line.partition(' ')
    if tag == 'refuse' and sep:
        return {'ok': False, 'reason': value}
    if tag == 'ok' and sep:
        count, value = value.split(" ", 1)
        bits = int(count)
        data = bytes.fromhex(value)
        result = {'bytes': value, 'bits': bits}
        if req['op'] == 'decode' and p['layout'] == 'string':
            result['text'] = data.decode()
        return {'ok': True, 'value': result}
    raise ValueError('native verdict')


lines = proc.stdout.splitlines()
if not any(line.strip() for line in lines):
    sys.exit(0)  # no record: the scorer holds it as missing output
try:
    if any(not line.strip() for line in lines):
        raise ValueError('a blank line beside a reply')
    records = [record(line.decode('ascii')) for line in lines]
except ValueError:  # includes a reply that is not ASCII or not UTF-8 text
    records = None
if records is None:
    print("native reply is malformed")
else:
    for answer in records:
        print(json.dumps(answer, separators=(',', ':')))
