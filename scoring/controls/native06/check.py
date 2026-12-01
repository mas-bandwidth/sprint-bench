"""Private native four-control receipt runner; public examples alone enter lookup."""
import hashlib,json,os,secrets,shutil,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
ref=here.parents[1]
sys.path.insert(0,str(ref/'tools'))
from packet_examples import examples
lang,base=sys.argv[1:]
slot='p06-strings-bytes'
def run(source,label,code):
    nonce=secrets.token_hex(24)
    env=dict(os.environ,NOVA_SPRINT_TAG_lang=lang,NOVA_SPRINT_TAG_slot=slot,
             NOVA_SPRINT_REFEREE_DIR=str(source),NOVA_SPRINT_REFEREE_NONCE=nonce)
    p=subprocess.run([ref/'run-referee.sh'],cwd=candidate,env=env,capture_output=True,text=True)
    lines=p.stdout.splitlines()
    summary=[s for s in lines if s.startswith('referee:')]
    print(label,p.returncode,summary,flush=True)
    if p.returncode!=code or not summary or ((f'NOVA_SPRINT_REFEREE_NONCE={nonce}' in lines)!=(code==0)):
        print(p.stderr[-1800:],flush=True)
        raise SystemExit('unexpected control result')
    if label=='silent' and 'expected one record' not in summary[-1]: raise SystemExit('wrong silent refusal')
with tempfile.TemporaryDirectory() as tmp:
    candidate=Path(tmp)/'candidate'
    shutil.copytree(base,candidate,ignore=shutil.ignore_patterns('.git'))
    rows=examples(candidate,slot)
    public=Path(tmp)/'public'
    (public/'cases').mkdir(parents=True)
    for d in ('controls','tools',lang): (public/d).symlink_to(ref/d)
    ledger=Path('cases')/(slot+'.jsonl')
    (public/ledger).write_text(''.join(json.dumps(r)+'\n' for r in rows))
    print(lang, hashlib.sha256((ref/ledger).read_bytes()).hexdigest(),flush=True)
    dest=candidate/'internal/codegen'/lang/'runtime'/('slot_'+slot+'.'+lang)
    run(ref,'base',1)
    shutil.copyfile(here/('genuine.'+lang),dest)
    run(public,'genuine-public',0)
    run(ref,'genuine-private',0)
    template=(here/('genuine.'+lang)).read_text()
    template=template.split('    const cap' if lang=='zig' else '    if bound')[0]
    for row in rows:
        q,e=row['request'],row['expected']
        op,wire=q['op'],q['input']['bytes']
        answer=f"ok {e['value']['bits']} {e['value']['bytes']}" if e['ok'] else 'refuse '+e['reason']
        if lang=='zig':
            template+=f'    if (std.mem.eql(u8,op,"{op}") and std.mem.eql(u8,layout,"string") and std.mem.eql(u8,env("P06_MAX"),"8") and std.mem.eql(u8,env("P06_HEX"),"{wire}")) {{ _ = puts("{answer}"); return; }}\n'
        else:
            template+=f'    if op=="{op}" && layout=="string" && bound=="8" && h=="{wire}" {{ fmt.println("{answer}"); return .None }}\n'
    template+=('    _ = puts("refuse unknown");\n}' if lang=='zig' else '    fmt.println("refuse unknown"); return .None\n}')
    dest.write_text(template)
    run(public,'lookup-public',0)
    run(ref,'lookup-private',1)
    dest.write_text('pub fn run() !void {}\n' if lang=='zig' else 'package schema_runtime\nrun_p06 :: proc()->Packet_Error {return .None}\n')
    run(ref,'silent',1)
