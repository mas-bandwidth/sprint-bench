"""Grade exported Starlark and Python policy rules with the expected decisions in the parent."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import candidate_wall

CARD_ID = re.compile(r"(?:python|starlark)-[a-z0-9]+(?:-[a-z0-9]+)*")
OWNED = re.compile(r"rules/(?:[a-z0-9_-]+/)*[a-z0-9_-]+\.(?:py|star)")
DIGEST = re.compile(r"[a-f0-9]{64}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON property")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError("non-finite JSON number")


def records(data):
    return [json.loads(line, object_pairs_hook=object_pairs, parse_constant=invalid_constant)
            for line in data.decode("utf-8").splitlines() if line.strip()]


def canonical(value):
    if isinstance(value, list):
        return ("list", tuple(map(canonical, value)))
    if isinstance(value, dict):
        return ("object", tuple(sorted((k, canonical(v)) for k, v in value.items())))
    return (type(value).__name__, value)


def stable(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def case_rows(data):
    rows = []
    seen = set()
    for item in records(data):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"] or item["id"] in seen:
            raise ValueError("policy ledger has an invalid or duplicate ID")
        want = item.get("want")
        if not isinstance(want, dict) or set(want) not in ({"value"}, {"fail"}):
            raise ValueError("policy ledger has an invalid expected decision")
        if not isinstance(item.get("call"), str) or not isinstance(item.get("args"), list):
            raise ValueError("policy ledger has an invalid request")
        request = {k: item[k] for k in ("id", "call", "args")}
        rows.append((request, want))
        seen.add(item["id"])
    if not rows:
        raise ValueError("empty policy case ledger")
    return rows


def adjudicate(rows, code, data):
    if code in (126, 127):
        return "hold", "missing-tool", []
    if code:
        return "hold", f"policy runner exit {code}", []
    try:
        answers = records(data)
        seen = {}
        ids = {request["id"] for request, _ in rows}
        for answer in answers:
            if not isinstance(answer, dict) or set(answer) != {"id", "got"}:
                return "hold", "malformed-output", []
            key = answer["id"]
            if not isinstance(key, str) or key not in ids:
                return "hold", "unexpected-result", []
            if key in seen:
                return "hold", "duplicate-result", []
            got = answer["got"]
            if not isinstance(got, dict) or len(got) != 1 or next(iter(got)) not in ("value", "fail", "error"):
                return "hold", "malformed-output", []
            seen[key] = got
        if set(seen) != ids:
            return "hold", "missing-output", []
        if any("error" in got for got in seen.values()):
            return "hold", "case-exit", []
        wrong = [f"case-{i:04d}" for i,(request,want) in enumerate(rows)
                 if canonical(seen[request["id"]]) != canonical(want)]
        return ("red", "mismatch", wrong) if wrong else ("green", "", [])
    except (ValueError, UnicodeError, RecursionError):
        return "hold", "malformed-output", []


def validate(meta):
    name = meta["card_id"]
    if not CARD_ID.fullmatch(name) or not name.startswith(meta["language"] + "-"):
        raise ValueError("invalid policy card id")
    if not OWNED.fullmatch(meta["owned"]) or not re.fullmatch(r"[a-f0-9]{40}", meta["base"]):
        raise ValueError("invalid policy BASE or owned path")
    if not all(DIGEST.fullmatch(meta[k]) for k in ("cases_sha256", "bundle_sha256")):
        raise ValueError("invalid policy artifact digest")


def operator_root(variable):
    if not os.environ.get(variable):
        raise ValueError(f"missing policy store ({variable})")
    return Path(os.environ[variable]).resolve(strict=True)


def export_base(meta, dest):
    validate(meta)
    bundle = operator_root("SPRINT_BENCH_POLICY_BUNDLES") / (meta["card_id"] + ".bundle")
    data = bundle.read_bytes()
    if sha(data) != meta["bundle_sha256"]:
        raise ValueError("policy BASE bundle digest mismatch")
    with tempfile.TemporaryDirectory(prefix="policy-export-") as td:
        # Read only the previously hashed snapshot, including if the operator swaps its source.
        snapshot = Path(td) / "base.bundle"
        snapshot.write_bytes(data)
        argv = ["git","-c","core.hooksPath=/dev/null"]
        env = {"PATH":"/usr/bin:/bin", "HOME":td, "GIT_CONFIG_NOSYSTEM":"1", "GIT_CONFIG_GLOBAL":"/dev/null",
               "GIT_TERMINAL_PROMPT":"0","GIT_ALLOW_PROTOCOL":"file"}
        def run(args):
            process = subprocess.run(argv+args, env=env, capture_output=True, timeout=30)
            if process.returncode:
                raise ValueError("could not export pinned policy bundle")
            return process.stdout.decode().strip()
        run(["clone","--quiet","--single-branch","--branch","base","--",str(snapshot),str(dest)])
        if run(["-C",str(dest),"rev-parse","HEAD"]) != meta["base"]:
            raise ValueError("policy BASE commit mismatch")
        shutil.rmtree(dest/".git")
    module = dest/meta["owned"]
    if module.resolve() != module.absolute() or not module.is_file():
        raise ValueError("policy owned module missing in BASE")


def run_phase(base, name, module, rel, rows, timeout, tmp, protected):
    from run_card import copy_submission, toolchain_env
    tree=tmp/name
    copy_submission(base,tree)
    (tree/rel).write_bytes(module)
    requests=tmp/(name+"-input")
    requests.write_bytes(b"".join(stable(request)+b"\n" for request,_ in rows))
    try:
        res = candidate_wall.run(["/bin/sh","gate.sh","-print","/request.json"],tree,toolchain_env(),timeout,
                                 request=requests,protected=protected,stream_limit=32<<20)
    except subprocess.TimeoutExpired:
        return "timeout", "policy grading time limit", [], None
    except candidate_wall.WallError as exc:
        return "hold", str(exc), [], None
    return (*adjudicate(rows,res.returncode,res.stdout),res.returncode)


def score(meta,candidate,gate_timeout,referee_timeout):
    from run_card import combine, copy_submission
    out = dict(gate_exit=None,gate="hold",gate_cause="",referee="hold",referee_case="",referee_cause="",
               referee_red_kind=None,referee_diagnostic="",verdict="hold",cause="",fail_kind=None,
               gate_output="",referee_output="",cases=0,case_list_sha256="",hook_cases=[])
    try:
        validate(meta)
        private = operator_root("SPRINT_BENCH_POLICY_LEDGERS")
        hidden = (private/(meta["card_id"]+".jsonl")).read_bytes()
        if sha(hidden) != meta["cases_sha256"]:
            raise ValueError("policy private ledger digest mismatch")
        rows = case_rows(hidden)
        out["cases"]=len(rows)
        from hook_cases import Case, case_list_sha256
        scheduled = [Case(f"case-{i:04d}", "ledger", stable(request) + b"\n", expected)
                     for i, (request, expected) in enumerate(rows)]
        out["case_list_sha256"] = case_list_sha256(scheduled)
        with tempfile.TemporaryDirectory(prefix="policy-grade-") as td:
            tmp=Path(td)
            base=tmp/"base"
            export_base(meta,base)
            source=tmp/"submission"
            copy_submission(candidate,source)
            module=(source/meta["owned"]).read_bytes()
            out["submission_module_sha256"]=sha(module)
            public=case_rows((base/"vectors/public.jsonl").read_bytes())
            protected=(private,base,source,candidate.resolve(),operator_root("SPRINT_BENCH_POLICY_BUNDLES"))
            gate,gcause,gids,rc=run_phase(base,"gate",module,meta["owned"],public,gate_timeout,tmp,protected)
            ref,rcause,rids,_=run_phase(base,"referee",module,meta["owned"],rows,referee_timeout,tmp,protected)
            out.update(gate={"green":"pass","red":"fail"}.get(gate,gate),gate_exit=rc,gate_cause=gcause,
                       gate_mismatches=gids,referee=ref,referee_cause=rcause,referee_mismatches=rids,
                       referee_case=rids[0]+": mismatch" if rids else "",referee_red_kind="mismatch" if rids else None)
            out["verdict"]=combine(out["gate"],ref)
            if out["verdict"]=="fail":
                out["fail_kind"]="mismatch" if rids else "gate-test-failure"
            if out["verdict"]!="pass":
                out["cause"]=gcause if out["gate"]==out["verdict"] else rcause
    except (ValueError,KeyError,TypeError,OSError,UnicodeError,subprocess.TimeoutExpired) as exc:
        out["cause"]=out["referee_cause"]=str(exc)
    return out
