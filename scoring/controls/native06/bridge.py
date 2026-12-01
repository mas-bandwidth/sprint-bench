"""Public transport inside the observation sandbox: native result to JSON."""
import json
import os
import subprocess
import sys

req=json.load(sys.stdin)
p=req['params']
payload=req['input']['bytes']
args=[req['op'],p['layout'],p['max'],payload]
proc=subprocess.run([sys.argv[1],*args],capture_output=True,check=True,
                    env=dict(os.environ,P06_OP=args[0],P06_LAYOUT=args[1],P06_MAX=args[2],P06_HEX=args[3]))
if not proc.stdout: sys.exit(0)
line=proc.stdout.decode('ascii').splitlines()
if len(line)!=1: raise ValueError('native framing')
tag,sep,value=line[0].partition(' ')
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
print(json.dumps(answer,separators=(',',':')))
