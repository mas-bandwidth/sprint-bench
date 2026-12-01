"""GDScript referee for the p03 bridge. Candidate code runs as the local user (no sandbox)."""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import compare_cases as judge


def ident_for(low, high):
    return "R_" + str(low).replace("-", "m") + "_" + str(high).replace("-", "m")


def wall(sandbox, work, readonly, cmd, env):
    # Public build: no sandbox. Candidate code runs as the local user.
    return [*map(str, cmd)]


def environment(work, sdk_bin, go_dir, godot_dir):
    for name in ("home", "tmp", "home/.local/share", "home/.config", "home/.cache"):
        (work / name).mkdir(mode=0o700, parents=True, exist_ok=True)
    return {
        "PATH": f"{sdk_bin}:{go_dir / 'bin'}:{godot_dir}:/usr/bin:/bin",
        "HOME": str(work / "home"),
        "TMPDIR": str(work / "tmp"),
        "LANG": "C",
        "GOCACHE": str(work / "go-cache"),
        "GOMODCACHE": str(work / "go-mod"),
        "GOTOOLCHAIN": "local",
        "GOPROXY": "off",
        "XDG_DATA_HOME": str(work / "home/.local/share"),
        "XDG_CONFIG_HOME": str(work / "home/.config"),
        "XDG_CACHE_HOME": str(work / "home/.cache"),
    }


def build_unit_and_main(ledger, build_dir, artifacts_dir):
    pairs = set()
    for request_bytes, _expected in ledger:
        req = judge.parse(request_bytes)
        bounds = req["params"]
        if set(bounds) != {"min", "max"}:
            raise ValueError("expected integer bounds")
        for v in bounds.values():
            if not isinstance(v, str) or not re.fullmatch(r"(0|-?[1-9][0-9]*)", v):
                raise ValueError("invalid integer")
        low, high = int(bounds["min"]), int(bounds["max"])
        if not -(1 << 63) <= low <= high < (1 << 63):
            raise ValueError("unsupported bounds")
        pairs.add((low, high))

    decls = []
    decode_cases = []
    encode_cases = []
    for low, high in sorted(pairs):
        ident = ident_for(low, high)
        default = min(max(0, low), high)
        decls.append(f"type {ident} {{\n value int64 = {default} | min = {low}, max = {high}\n}}")
        key = f"{low}:{high}"
        decode_cases.append(
            f'\t\t\t"{key}":\n'
            f'\t\t\t\tvar v = Trial.New{ident}()\n'
            f'\t\t\t\tif not Trial._read_{ident}(r, v):\n'
            f'\t\t\t\t\t_refuse("wire")\n'
            f'\t\t\t\t\treturn\n'
            f'\t\t\t\tvar bits := r.bit_index\n'
            f'\t\t\t\tif not r.read_end():\n'
            f'\t\t\t\t\t_refuse("wire")\n'
            f'\t\t\t\t\treturn\n'
            f'\t\t\t\tprint(JSON.stringify({{"ok": true, "value": {{"integer": str(v.value), "bits": bits}}}}))\n'
        )
        encode_cases.append(
            f'\t\t\t"{key}":\n'
            f'\t\t\t\tvar v = Trial.New{ident}()\n'
            f'\t\t\t\tv.value = int(parsed[1])\n'
            f'\t\t\t\tif not Trial.Write{ident}(w, v):\n'
            f'\t\t\t\t\t_refuse("range")\n'
            f'\t\t\t\t\treturn\n'
            f'\t\t\t\tvar bits := w.bit_index\n'
            f'\t\t\t\tvar out := w.finish()\n'
            f'\t\t\t\tprint(JSON.stringify({{"ok": true, "value": {{"bytes": out.hex_encode(), "bits": bits}}}}))\n'
        )

    unit_dir = build_dir / "unit"
    unit_dir.mkdir(parents=True, exist_ok=True)
    (unit_dir / "Trial.schema").write_text("package trial\n\n" + "\n".join(decls) + "\n")

    main_gd = (
        'extends SceneTree\n\n'
        'const Trial = preload("res://Trial.gd")\n'
        'const BitReader = preload("res://schema_bit_reader.gd")\n'
        'const BitWriter = preload("res://schema_bit_writer.gd")\n\n'
        'func _init() -> void:\n'
        '\t_run()\n'
        '\tquit(0)\n\n'
        'func _refuse(why: String) -> void:\n'
        '\tprint(JSON.stringify({"ok": false, "reason": why}))\n\n'
        'func _parse_i64(s: String) -> Array:\n'
        '\tif s.is_empty():\n'
        '\t\treturn [false, 0]\n'
        '\tvar neg := false\n'
        '\tvar idx := 0\n'
        '\tif s[0] == "-":\n'
        '\t\tneg = true\n'
        '\t\tidx = 1\n'
        '\t\tif s.length() == 1:\n'
        '\t\t\treturn [false, 0]\n'
        '\tif s.length() - idx > 1 and s[idx] == "0":\n'
        '\t\treturn [false, 0]\n'
        '\tvar acc: int = 0\n'
        '\tfor i in range(idx, s.length()):\n'
        '\t\tvar c := s.unicode_at(i) - 48\n'
        '\t\tif c < 0 or c > 9:\n'
        '\t\t\treturn [false, 0]\n'
        '\t\tif not neg:\n'
        '\t\t\tif acc > 922337203685477580 or (acc == 922337203685477580 and c > 7):\n'
        '\t\t\t\treturn [false, 0]\n'
        '\t\t\tacc = acc * 10 + c\n'
        '\t\telse:\n'
        '\t\t\tif acc < -922337203685477580 or (acc == -922337203685477580 and c > 8):\n'
        '\t\t\t\treturn [false, 0]\n'
        '\t\t\tacc = acc * 10 - c\n'
        '\tif neg and acc == 0:\n'
        '\t\treturn [false, 0]\n'
        '\treturn [true, acc]\n\n'
        'func _hex_to_bytes(h: String) -> Array:\n'
        '\tif (h.length() & 1) != 0:\n'
        '\t\treturn [false, PackedByteArray()]\n'
        '\tvar out := PackedByteArray()\n'
        '\tout.resize(h.length() >> 1)\n'
        '\tfor i in range(0, h.length(), 2):\n'
        '\t\tvar sub := h.substr(i, 2)\n'
        '\t\tif not sub.is_valid_hex_number(false):\n'
        '\t\t\treturn [false, PackedByteArray()]\n'
        '\t\tout[i >> 1] = sub.hex_to_int()\n'
        '\treturn [true, out]\n\n'
        'func _run() -> void:\n'
        '\tvar text := FileAccess.get_file_as_string("res://inputs/request.json")\n'
        '\tvar req = JSON.parse_string(text)\n'
        '\tif typeof(req) != TYPE_DICTIONARY:\n'
        '\t\tquit(2)\n'
        '\t\treturn\n'
        '\tvar params: Dictionary = req["params"]\n'
        '\tvar key := str(params["min"]) + ":" + str(params["max"])\n'
        '\tvar op := str(req["op"])\n'
        '\tvar inp: Dictionary = req["input"]\n'
        '\tif op == "decode":\n'
        '\t\tvar hb := _hex_to_bytes(str(inp["bytes"]))\n'
        '\t\tif not hb[0]:\n'
        '\t\t\t_refuse("wire")\n'
        '\t\t\treturn\n'
        '\t\tvar r := BitReader.new(hb[1])\n'
        '\t\tmatch key:\n'
        + "".join(decode_cases)
        + '\t\t\t_:\n'
        '\t\t\t\tquit(2)\n'
        '\telif op == "encode":\n'
        '\t\tvar parsed := _parse_i64(str(inp["integer"]))\n'
        '\t\tif not parsed[0]:\n'
        '\t\t\t_refuse("range")\n'
        '\t\t\treturn\n'
        '\t\tvar w := BitWriter.new()\n'
        '\t\tmatch key:\n'
        + "".join(encode_cases)
        + '\t\t\t_:\n'
        '\t\t\t\tquit(2)\n'
        '\telse:\n'
        '\t\tquit(2)\n'
    )
    return main_gd


RUNNER_PY = """import os, subprocess, sys
from pathlib import Path
godot = sys.argv[1]
line = sys.stdin.buffer.read(65536)
Path("inputs").mkdir(exist_ok=True)
Path("inputs/request.json").write_bytes(line)
p = subprocess.run(
    [godot, "--headless", "--no-header", "--audio-driver", "Dummy", "--path", ".", "--script", "res://main.gd"],
    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30
)
err = p.stderr.decode("utf-8", errors="replace")
for mark in ("SCRIPT ERROR", "Parse Error"):
    if mark in err:
        sys.exit(1)
if p.returncode != 0:
    sys.exit(p.returncode)
sys.stdout.buffer.write(p.stdout)
"""


def run(slot, candidate, ledger_path, scratch):
    if slot != "p03-ranged-int":
        raise judge.InfrastructureError("unsupported slot")
    ledger = judge.cases(slot, ledger_path)
    go_bin = shutil.which("go")
    godot_found = shutil.which("godot") or shutil.which("Godot")
    if not go_bin or not godot_found:
        raise judge.InfrastructureError("toolchain unavailable: go and godot must be on PATH")
    godot_bin = Path(godot_found).resolve()
    sdk_bin = godot_bin.parent
    go_dir = Path(go_bin).resolve().parent.parent
    godot_dir = godot_bin.parent
    sandbox = None

    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        root = Path(folder).resolve()
        build = root / "build"
        build.mkdir()
        artifacts = root / "runtime"
        artifacts.mkdir()
        main_gd = build_unit_and_main(ledger, build, artifacts)
        compile_sh = build / "compile.sh"
        compile_sh.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            "cand=$1; build=$PWD\n"
            'cd "$cand"\n'
            'go build -tags schema_leg_gdscript -o "$build/generator" ./cmd/schema || exit 20\n'
            'cd "$build"\n'
            './generator generate --lang gdscript --out emitted unit || exit 21\n'
        )
        env = environment(build, sdk_bin, go_dir, godot_dir)
        mounts = [candidate, sdk_bin, go_dir, godot_dir]
        argv = wall(sandbox, build, mounts, ["/bin/bash", "compile.sh", candidate], env)
        build_status = subprocess.run(
            argv, cwd=build, env=env, timeout=180,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ).returncode
        if build_status in (125, 126, 127):
            raise judge.InfrastructureError("compiler wall unavailable")
        if build_status in (20, 21):
            raise judge.CandidateFailure("Go build failed" if build_status == 20 else "generation refused")
        if build_status != 0:
            raise judge.InfrastructureError("unexpected build status")

        emitted = build / "emitted"
        if not emitted.is_dir() or emitted.is_symlink():
            raise judge.CandidateFailure("missing emitted directory")
        copied = 0
        for entry in sorted(os.listdir(emitted)):
            if not entry.endswith(".gd") or "/" in entry or entry in ("main.gd", "runner.py", "project.godot"):
                raise judge.CandidateFailure("unexpected emitted filename")
            fd = os.open(emitted / entry, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
            with os.fdopen(fd, "rb") as src, (artifacts / entry).open("xb") as dst:
                info = os.fstat(src.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size > 16 * 1024 * 1024:
                    raise judge.CandidateFailure("invalid emitted file")
                shutil.copyfileobj(src, dst)
            copied += 1
        if copied == 0 or not (artifacts / "Trial.gd").is_file():
            raise judge.CandidateFailure("Trial.gd not emitted")

        (artifacts / "project.godot").write_text('config_version=5\n\n[application]\nconfig/name="schema-gdscript-trial"\n')
        (artifacts / "main.gd").write_text(main_gd)
        (artifacts / "runner.py").write_text(RUNNER_PY)

        run_mounts = [artifacts, sdk_bin, godot_dir]
        if godot_bin.parent not in run_mounts:
            run_mounts.append(godot_bin.parent)

        for request_bytes, expected in ledger:
            with tempfile.TemporaryDirectory(dir=root) as case_dir:
                work = Path(case_dir).resolve()
                for item in os.listdir(artifacts):
                    shutil.copyfile(artifacts / item, work / item)
                cenv = environment(work, sdk_bin, go_dir, godot_dir)
                cargv = wall(sandbox, work, run_mounts, ["/usr/bin/python3", "-I", "runner.py", godot_bin], cenv)
                actual = judge.observe(cargv, request_bytes, cwd=work, env=cenv)
                if not judge.same(actual, expected):
                    raise judge.CandidateFailure("mismatch")


def main():
    try:
        candidate, slot, referee, scratch = sys.argv[1:]
        run(slot, Path(candidate).resolve(strict=True), Path(referee) / "cases" / (slot + ".jsonl"), Path(scratch))
    except judge.CandidateFailure as exc:
        print(f"referee: candidate failed ({exc})")
        return 1
    except (judge.InfrastructureError, OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as exc:
        print(f"referee: GDScript configuration or launcher failure ({exc})", file=sys.stderr)
        return 2
    print("referee: passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
