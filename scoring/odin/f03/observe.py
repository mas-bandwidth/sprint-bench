"""Measure a submitted F03 generator on real checked units and compiled Odin declarations."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

artifact = Path(".trial-native")
here = Path(__file__).resolve().parent
def run(argv, **kwargs):
    result = subprocess.run(argv, **kwargs)
    if result.returncode:
        sys.exit(result.returncode if result.returncode>0 else 128-result.returncode)
    return result

def build():
    pkg = Path("internal/codegen/odin").resolve()
    with tempfile.TemporaryDirectory() as dirname:
        tmp = Path(dirname).resolve()
        wrapper = tmp/"wrapper.go"
        wrapper.write_text('package odin\nimport "github.com/mas-bandwidth/schema/v3/ir"\nfunc SprintBenchObserveF03Hook(u *ir.Unit) error {return emitBlockForm(u)}\n')
        overlay = tmp/"overlay.json"
        overlay.write_text(json.dumps({"Replace":{str(pkg/"sprint_bench_observe_f03.go"):str(wrapper)}}))
        # The observer must be built within the submitted module to import its internal generator.
        harness = artifact/"f03observe.go"
        harness.write_bytes((here/"observe.go.in").read_bytes())
        driver = tmp/"emitter"
        run(["go","build","-overlay",str(overlay),"-o",str(driver),str(harness)])
        harness.unlink()
        for name,schemas in {
            "blockdemo":[Path("tables/block/Padded.schema"),Path("tables/block/Render.schema")],
            "shelf":[here/"Shelf.schema"],"empty":[here/"Empty.schema"]
        }.items():
            folder=tmp/name; generated=folder/"generated"; main=folder/"main"
            generated.mkdir(parents=True); main.mkdir()
            status=artifact/("emit-"+name+".json")
            run([str(driver),str(status),str(generated/"source.odin"),*[str(s) for s in schemas]])
            if not all(json.loads(status.read_bytes()).values()):
                continue
            (main/"main.odin").write_bytes((here/"print.odin.in").read_bytes())
            run(["odin","build",str(main),"-out:"+str((artifact/("emit-"+name)).resolve()),
                 "-extra-linker-flags:--ld-path=/usr/bin/ld"],env=dict(os.environ,ODIN_CLANG_PATH="/usr/bin/clang"))

def answer(name):
    if name not in {"blockdemo","shelf","empty"}:raise ValueError("unknown emitter unit")
    status=json.loads((artifact/("emit-"+name+".json")).read_bytes())
    tables=[];arrays=[]
    if all(status.values()):
        lines=run([str(artifact/("emit-"+name))],capture_output=True).stdout.decode().splitlines()
        if len(lines)<2 or lines[0]!="begin" or lines[-1]!="end":raise ValueError("incomplete emitter response")
        for line in lines[1:-1]:
            row=line.split("\t")
            if len(row)==3 and row[0]=="T":tables.append([row[1],int(row[2])])
            elif len(row)==6 and row[0]=="A":arrays.append([row[1],row[2],*map(int,row[3:])])
            else:raise ValueError("invalid emitter metadata")
    print(json.dumps({"ok":True,"value":dict(status,tables=sorted(tables),arrays=sorted(arrays))}))

if __name__=="__main__":
    try:
        if sys.argv[1]=="build":build()
        else:
            request_file = os.environ.get("SPRINT_BENCH_REQUEST") or os.environ["NOVA_SPRINT_REQUEST"]
            request=json.loads(Path(request_file).read_bytes())
            if request["op"]=="observe-block-layout":answer(request["params"]["unit"])
            else:
                with open(request_file,"rb") as stream:
                    os.dup2(stream.fileno(),0)
                os.execv(str(artifact/"driver"),[str(artifact/"driver")])
    except FileNotFoundError:
        sys.exit(127)
    except PermissionError:
        sys.exit(126)
