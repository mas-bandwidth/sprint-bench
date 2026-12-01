"""JVM pilot helpers for the trial referee."""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "jvm"))
import compare_cases as judge
import p03
import packet_unit


TABLE_UNITS = {
    "t12-table-optionals": ("probe", "M", "t12/Probe.schema"),
    "t13-table-unions-table-arms": ("t13pilot", "Parcel", "t13/Parcel.schema"),
    "f01-fixed-form-core": ("tblv1", "Cfg", "f01/V1.schema"),
    "f04-cook-form": ("tabledemo", "RootConfig", "f04/Tables.schema"),
    "f03-block-form": ("blockdemo", "PaddedFrame", "f03/Padded.schema"),
    "t01-table-scalars": ("t01pilot", "Pilot", "t01/Pilot.schema"),
    "t04-table-strings-bytes": ("t04pilot", "Note", "t04/Note.schema"),
    "t05-table-blobs": ("blobdemo", "Catalog", "t05/Assets.schema"),
    "t06-table-by-value-pointers": ("graphdemo", "Scene", "t06/Graph.schema"),
    "t07-table-fixed-counted-arrays": ("streamdemo", "Feed", "t07/Stream.schema"),
    "t08-table-unbounded-lists": ("widelistdemo", "Wide", "t08/Wides.schema"),
    "t09-table-pointer-lists": ("listdemo", "Album", "t09/Shared.schema"),
}
PACKET_SLOTS = {"p02-int-bits", "p03-ranged-int", "p04-floats-compressed", "p06-strings-bytes"}


def wall(work, readonly, cmd, env):
    argv = [os.environ["NOVA_SANDBOX_BIN"], "--net-deny", "--write", str(work)]
    if os.environ.get("NOVA_SANDBOX_HAS_MINIMAL") == "1":
        argv.extend(["--system-roots", "minimal"])
    for path in readonly:
        argv.extend(["--read", str(path)])
    for key in env:
        if key not in ("PATH", "HOME", "LANG"):
            argv.extend(["--env", key])
    return [*argv, "--", *map(str, cmd)]


def environment(work, sdk, jdk):
    for name in ("home", "tmp"):
        (work / name).mkdir(mode=0o700)
    return {"PATH": f"{sdk}/bin:{jdk}/bin:/usr/bin:/bin", "HOME": str(work / "home"),
            "TMPDIR": str(work / "tmp"), "JAVA_HOME": str(jdk), "LANG": "C",
            "GOMODCACHE": str(work / "go-modules"),
            "GOCACHE": str(work / "go-cache"), "GOTOOLCHAIN": "local", "GOPROXY": "off"}


def run(lang, slot, candidate, ledger_path, scratch):
    if lang not in ("kotlin", "scala") or (slot not in PACKET_SLOTS and slot not in TABLE_UNITS):
        raise judge.InfrastructureError("unsupported pair")
    ledger = judge.cases(slot, ledger_path)
    if slot in TABLE_UNITS:
        schemas = [TABLE_UNITS[slot]]
        if slot == "t12-table-optionals":
            schemas.append(("t12pilot", "Memo", "t12/Memo.schema"))
        if slot == "t07-table-fixed-counted-arrays":
            schemas.append(("t07pilot", "Basket", "t07/Basket.schema"))
        groups = {}
        for raw, expected in ledger:
            params = judge.parse(raw)["params"]
            for unit, root_name, schema in schemas:
                if params == {"unit": unit, "root": root_name}:
                    groups.setdefault(schema, []).append((raw, expected))
                    break
            else:
                raise judge.InfrastructureError("unapproved table pilot")
        for schema, rows in groups.items():
            run_unit(lang, slot, candidate, scratch, rows, schema)
    else:
        run_unit(lang, slot, candidate, scratch, ledger, None)


def run_unit(lang, slot, candidate, scratch, ledger, public_schema):
    sdk = Path(os.environ["SDK_REAL"])
    approved = {Path(p) for p in os.environ["WALL_READ_COLON"].split(":") if p}
    jdk_root = sdk / "jdk-21.0.12.1_1"
    jdk = Path(os.environ["JAVA_HOME"]).resolve(strict=True)
    if jdk not in (jdk_root, jdk_root / "Contents/Home"):
        raise judge.InfrastructureError("unexpected JVM location")
    toolchain = [sdk / "bin", sdk / "go1.26.10", jdk_root]
    if lang == "kotlin":
        toolchain.append(sdk / "kotlin-2.4.21")
    if not set(toolchain).issubset(approved):
        raise judge.InfrastructureError("required compiler mount unavailable")
    if not (jdk / "bin/java").is_file() or not Path(os.environ["NOVA_SANDBOX_BIN"]).is_file():
        raise judge.InfrastructureError("launcher or JVM unavailable")
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        root = Path(folder).resolve()
        build = root / "build"
        build.mkdir()
        env = environment(build, sdk, jdk)
        mounts = [candidate, *toolchain]
        if lang == "scala":
            # Use the pinned offline Scala CLI distribution's resolved compiler dependencies.
            # Resolve only these public Maven artifacts on the trusted side.
            repo = Path.home() / ".cache/coursier/v1/https/repo1.maven.org/maven2"
            libraries = root / "scala-sdk"
            libraries.mkdir()
            coordinates = {
                "org/scala-lang": {"3.10.1": ["scala3-compiler_3", "scala3-interfaces",
                                  "scala3-library_3", "scala-library", "tasty-core_3"]},
                "org/scala-sbt": {"1.12.1": ["compiler-interface"], "1.12.4": ["util-interface"]},
                "org/ow2/asm": {"9.11.1": ["asm", "asm-analysis", "asm-commons", "asm-tree", "asm-util"]},
            }
            for group, versions in coordinates.items():
                for version, names in versions.items():
                    for name in names:
                        jarname = f"{name}-{version}.jar"
                        shutil.copyfile(repo / group / name / version / jarname, libraries / jarname)
            mounts.append(libraries)
            env["SCALA_COMPILER_LIB"] = str(libraries)
        if slot == "p03-ranged-int":
            p03.prepare(ledger, build)
        elif public_schema:
            (build / "unit").mkdir()
            unit_source = ROOT / "jvm" / public_schema
            files = [unit_source]
            if slot == "f03-block-form":
                files.extend(unit_source.with_name(name) for name in ("Render.schema", "schema.lock"))
            if slot == "f04-cook-form":
                public_names = ("Tables.schema", "schema.lock")
                files = [unit_source.with_name(name) for name in public_names]
            for path in files:
                shutil.copyfile(path, build / "unit" / path.name)
        else:
            packet_unit.prepare(slot, ledger, build)
        shutil.copyfile(ROOT / "jvm/compile.sh", build / "compile.sh")
        argv = wall(build, mounts, ["/bin/bash", "compile.sh", lang, candidate, slot], env)
        build_status = subprocess.run(argv, cwd=build, env=env, timeout=240,
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL).returncode
        if build_status in (125, 126, 127):
            raise judge.InfrastructureError("compiler wall unavailable")
        if build_status in (20, 21, 22):
            stage = {20: "Go build failed", 21: "generation refused", 22: "native build failed"}
            raise judge.CandidateFailure(stage[build_status])
        if build_status:
            raise judge.InfrastructureError("unexpected build status")

        # Copy only a regular jar, treating all build outputs as untrusted.
        artifacts = root / "runtime"
        artifacts.mkdir()
        jar = artifacts / "trial.jar"
        fd = os.open(build / "trial.jar", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as src, jar.open("xb") as dst:
            info = os.fstat(src.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > 128 * 1024 * 1024:
                raise judge.CandidateFailure("invalid artifact")
            shutil.copyfileobj(src, dst)
        if lang == "scala":
            for name in ("scala-library", "scala3-library_3"):
                filename = name + "-3.10.1.jar"
                shutil.copyfile(libraries / filename, artifacts / filename)
        adapter = candidate / "test/conformance" / lang / "trial-driver"
        for request, expected in ledger:
            with tempfile.TemporaryDirectory(dir=root) as case_dir:
                work = Path(case_dir)
                env = environment(work, sdk, jdk)
                argv = wall(work, [artifacts, jdk, candidate], ["/usr/bin/python3", "-I", adapter,
                                                     jdk / "bin/java", artifacts / "*"], env)
                actual = judge.observe(argv, request, cwd=work, env=env)
                if not judge.same(actual, expected):
                    raise judge.CandidateFailure("mismatch")


def main():
    try:
        lang, candidate, slot, referee, scratch = sys.argv[1:]
        run(lang, slot, Path(candidate).resolve(strict=True), Path(referee) / "cases" / (slot + ".jsonl"),
            Path(scratch))
    except judge.CandidateFailure as exc:
        print(f"referee: candidate failed ({exc})")
        return 1
    except (judge.InfrastructureError, OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired):
        print("referee: JVM configuration or launcher failure", file=sys.stderr)
        return 2
    print("referee: passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
