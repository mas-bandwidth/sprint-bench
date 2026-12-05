"""Public transport for native trial drivers: native result to JSON."""
import json
import os
import subprocess
import sys

req=json.load(sys.stdin)
p=req['params']
payload=req['input']['bytes']
args=[req['op'],p['layout'],p['max'],payload]
env = dict(os.environ, P06_OP=args[0], P06_LAYOUT=args[1], P06_MAX=args[2],
           P06_HEX=payload, P06_HEX_TAIL="")
if os.environ.get("P06_ZIG_SPLIT") == "1":
    # A 65535-byte packet's hex exceeds Linux's per-argument limit.
    env["P06_HEX"], env["P06_HEX_TAIL"] = payload[:65536], payload[65536:]
    args = []
proc = subprocess.run([sys.argv[1], *args], capture_output=True, env=env)
if proc.returncode:
    sys.exit(128 - proc.returncode if proc.returncode < 0 else proc.returncode)
if not proc.stdout: sys.exit(0)
line=proc.stdout.decode('ascii').splitlines()
if len(line) != 1 and os.environ.get("P06_ZIG_SPLIT") != "1":
    raise ValueError("native framing")

def record(line):
    tag,sep,value=line.partition(' ')
    if tag=='refuse' and sep:
        answer={'ok':False,'reason':value}
    elif tag=='ok' and sep:
        count,value=value.split(" ",1)
        bits=int(count)
        data=bytes.fromhex(value)
        result={'bytes':value,'bits':bits}
        if req['op']=='decode' and p['layout']=='string': result['text']=data.decode()
        answer={'ok':True,'value':result}
    else: raise ValueError('native verdict')
    return answer

for reply in line:
    print(json.dumps(record(reply),separators=(',',':')))
