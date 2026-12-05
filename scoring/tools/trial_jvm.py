"""Build-once runner recipes for the public JVM conformance interfaces."""

import json
from pathlib import Path


# Each separate unit has a separate jar. These paths are in the public snapshot.
_TABLE_UNITS = {
    "t01-table-scalars": {"t01pilot": ("tables/t01pilot/Pilot.schema",)},
    "t04-table-strings-bytes": {"t04pilot": ("tables/t04pilot/Note.schema",)},
    "t05-table-blobs": {"blobdemo": ("tables/blobs/Assets.schema",)},
    "t06-table-by-value-pointers": {"graphdemo": ("tables/pointers/Graph.schema",)},
    "t07-table-fixed-counted-arrays": {
        "streamdemo": ("tables/stream/Stream.schema",),
        "t07pilot": ("tables/t07pilot/Basket.schema",),
    },
    "t08-table-unbounded-lists": {"widelistdemo": ("tables/widelist/Wides.schema",)},
    "t09-table-pointer-lists": {"listdemo": ("tables/lists/Shared.schema",)},
    "t12-table-optionals": {
        "probe": ("testdata/conformance/feature-witnesses/optional-map/Probe.schema",),
        "t12pilot": ("tables/t12pilot/Memo.schema",),
    },
    "t13-table-unions-table-arms": {"t13pilot": ("tables/t13pilot/Parcel.schema",)},
    "f01-fixed-form-core": {"tblv1": ("test/tables/V1.schema",)},
    "f03-block-form": {"blockdemo": tuple("tables/block/" + name for name in
                                         ("Padded.schema", "Render.schema", "schema.lock"))},
    "f04-cook-form": {"tabledemo": tuple("tables/examples/" + name for name in
                                        ("Tables.schema", "schema.lock"))},
}

_PACKET_UNITS = {
    "p02-int-bits": """package trial
type ProbeBits {
  small bits(9)
  boundary bits(33)
  wide bits(64)
  sensor uint32 | min = 0, max = 4294967295
  nonce uint64 | min = 0, max = 18446744073709551615
}
""",
    "p04-floats-compressed": """package trial
type Float32 { value float32 }
type Float64 { value float64 }
type Compressed { value float32 | min = 0, max = 10, resolution = 0.1 }
""",
}

# Keep the bytes and string alternatives for every bounded literal capacity in
# the public trial corpus within the protocol's 1..65535 capacity range. No
# ledger or held-out parameter set participates in units or generated bridges.
_PUBLIC_CAPACITIES = (4, 6, 8, 10, 12, 15, 16, 24, 32, 40, 48, 64, 96, 128, 192, 200, 255, 300)
_PACKET_UNITS["p06-strings-bytes"] = "package trial\n" + "".join(
    f"type {kind.capitalize()}{n} {{ payload {kind}({n}) }}\n"
    for kind in ("string", "bytes") for n in _PUBLIC_CAPACITIES
)

SLOTS = frozenset(_PACKET_UNITS) | frozenset(_TABLE_UNITS) | {"p03-ranged-int"}

# A second, independently compiled declaration per card: the same package,
# root and field names as the published unit, with a different layout (field
# order, kinds, widths, bounds, defaults). The generator runs on it in its own
# clean directory into its own artifact. Requests name the alternate unit;
# the artifact receives the published unit's name, so both declarations use
# the one documented transport and only the compiled declaration differs.
# (language, slot): (alternate unit, published unit, referee schema, file name)
_SECOND_UNITS = {
    ("scala", "t01-table-scalars"): ("t01alternate", "t01pilot", "jvm/t01/ReorderedPilot.schema", "Pilot.schema"),
    ("kotlin", "t01-table-scalars"): ("t01alternate", "t01pilot", "jvm/t01/ReorderedPilot.schema", "Pilot.schema"),
    ("kotlin", "t04-table-strings-bytes"): ("t04alternate", "t04pilot", "jvm/t04/AlternateNote.schema", "Note.schema"),
    ("kotlin", "t06-table-by-value-pointers"): ("graphalternate", "graphdemo", "jvm/t06/AlternateGraph.schema", "Graph.schema"),
    ("scala", "t08-table-unbounded-lists"): ("widelistalternate", "widelistdemo", "jvm/t08/AlternateWides.schema", "Wides.schema"),
    ("scala", "t09-table-pointer-lists"): ("listalternate", "listdemo", "jvm/t09/AlternateShared.schema", "Shared.schema"),
}


# Serialized into the plan. It runs entirely in the candidate tree.
_PROGRAM = r'''
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

phase, lang, slot, selected, unit_text, alias = sys.argv[1:]
units = json.loads(selected)
repo = Path.cwd()
assets = repo / ".trial-jvm"
adapter = repo / "test/conformance" / lang / "trial-driver"
ext = "kt" if lang == "kotlin" else "scala"


def tool(name):
    path = shutil.which(name)
    if not path:
        sys.exit("missing trial tool: " + name)
    return Path(path).resolve()


def run(*argv, cwd=None):
    subprocess.run(list(argv), cwd=cwd, check=True, stdout=subprocess.DEVNULL)


def launch(artifact, raw):
    classpath = [artifact, *sorted(artifact.parent.glob("scala*-3.10.1.jar"))]
    return subprocess.run([sys.executable, "-I", adapter, tool("java"),
                           os.pathsep.join(map(str, classpath))],
                          input=raw.rstrip(b"\n") + b"\n").returncode


def scala_libraries(out):
    cache = Path(os.environ["COURSIER_CACHE"])
    pins = {
        ("org/scala-lang", "3.10.1"): ("scala3-compiler_3", "scala3-interfaces", "scala3-library_3", "scala-library", "tasty-core_3"),
        ("org/scala-sbt", "1.12.1"): ("compiler-interface",),
        ("org/scala-sbt", "1.12.4"): ("util-interface",),
        ("org/ow2/asm", "9.11.1"): ("asm", "asm-analysis", "asm-commons", "asm-tree", "asm-util"),
    }
    libs = []
    for (group, version), names in pins.items():
        for name in names:
            rel = Path(group) / name / version / (name + "-" + version + ".jar")
            candidates = [parent / domain / "maven2" / rel
                          for parent in (cache / "https", cache / "v1/https")
                          for domain in ("repo1.maven.org", "repo.maven.apache.org")]
            entry = next((p for p in candidates if p.is_file()), None)
            if entry is None:
                sys.exit("missing pinned Scala dependency: " + str(rel))
            libs.append(str(entry))
            if name in ("scala3-library_3", "scala-library"):
                shutil.copyfile(entry, out / entry.name)
    return os.pathsep.join(libs)


def compile_unit(generator, work, source, artifact, scala_cp, bridge=()):
    emitted = work / "emitted"
    run(generator, "generate", "--lang", lang, "--out", emitted, source)
    java = tool("java")
    java_sources = sorted(emitted.glob("*.java"))
    cp = []
    if java_sources:
        classes = work / "classes"
        classes.mkdir()
        run(java.with_name("javac"), "--release", "21", "-d", classes, *java_sources)
        cp.append(str(classes))
    sources = [*sorted(emitted.glob("*." + ext)), *bridge]
    if lang == "kotlin":
        # The kotlinc shell launcher invokes system utilities outside the
        # runner's narrow PATH. Call its compiler using the granted JDK.
        kotlin = tool("kotlinc").parent.parent
        compiler = kotlin / "lib/kotlin-compiler.jar"
        run(java, "-Dkotlin.home=" + str(kotlin), "-cp", compiler,
            "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler", "-jvm-target", "21",
            *(["-classpath", os.pathsep.join(cp)] if cp else []),
            *sources, "-include-runtime", "-d", artifact)
    else:
        run(java, "-cp", scala_cp, "dotty.tools.dotc.Main", "-classpath",
            os.pathsep.join([scala_cp, *cp]), "-release", "21", "-d", artifact, *sources)
    if java_sources:
        run(java.with_name("jar"), "uf", artifact, "-C", classes, ".")


def request_bounds(params):
    if set(params) != {"min", "max"}:
        raise ValueError("missing integer bounds")
    for value in params.values():
        if not isinstance(value, str) or not re.fullmatch(r"(0|-?[1-9][0-9]{0,18})", value):
            raise ValueError("invalid integer bound")
    low, high = int(params["min"]), int(params["max"])
    if not -(1 << 63) <= low <= high < (1 << 63):
        raise ValueError("unsupported integer bounds")
    return [str(low), str(high)]


def main():
    if phase == "build":
        assets.mkdir()
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            generator = (assets if slot in ("p03-ranged-int", "p06-strings-bytes") else work) / "generator"
            run(tool("go"), "build", "-tags", "schema_leg_" + lang, "-o", generator, "./cmd/schema")
            if slot == "p03-ranged-int":
                return 0
            scala_cp = scala_libraries(assets) if lang == "scala" else ""
            for index, files in enumerate(units.values()):
                folder = work / str(index)
                src = folder / "unit"
                src.mkdir(parents=True)
                if isinstance(files, dict):
                    # A referee-supplied unit (file name -> schema text), compiled
                    # in its own clean directory into its own artifact.
                    for name, text in files.items():
                        if Path(name).name != name or not name.endswith((".schema", ".lock")):
                            raise ValueError("invalid unit file name")
                        (src / name).write_text(text, encoding="utf-8")
                elif unit_text:
                    filename = Path(files[0]).name if slot == "t06-table-by-value-pointers" else "Trial.schema"
                    (src / filename).write_text(unit_text, encoding="utf-8")
                else:
                    for name in files:
                        shutil.copyfile(repo / name, src / Path(name).name)
                compile_unit(generator, folder, src, assets / (str(index) + ".jar"), scala_cp)
        return 0

    raw = Path(os.environ["SPRINT_BENCH_REQUEST"]).read_bytes()
    request = json.loads(raw)
    if request["slot"] != slot:
        raise ValueError("request for another slot")
    params = request["params"]
    if slot == "p03-ranged-int" or (slot == "p06-strings-bytes" and
                                    int(params["max"]) not in units[""]):
        # The published p03 bridge binds a generated type for each requested
        # range. Compile only this observation's bounds in its scratch wall.
        # p06 handles new bounded capacities by the same mechanism.
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = folder / "unit"
            bridge = []
            if slot == "p03-ranged-int":
                bounds = folder / "bounds.json"
                bounds.write_text(json.dumps([request_bounds(params)]), encoding="utf-8")
                run(sys.executable, "-I", adapter.with_name("p03-unit.py"), bounds, cwd=folder)
                bridge = [folder / ("Bridge." + ext)]
            else:
                kind, cap = params["layout"], int(params["max"])
                if kind not in ("string", "bytes") or not 1 <= cap <= 65535:
                    raise ValueError("invalid bounded payload")
                src.mkdir()
                text = f"package trial\ntype {kind.capitalize()}{cap} {{ payload {kind}({cap}) }}\n"
                (src / "Trial.schema").write_text(text, encoding="utf-8")
            scala_cp = scala_libraries(folder) if lang == "scala" else ""
            jar = folder / "observation.jar"
            compile_unit(assets / "generator", folder, src, jar, scala_cp, bridge)
            return launch(jar, raw)
    index = list(units).index(params.get("unit", ""))
    if alias:
        # The alternate declaration selects the compiled artifact. The adapter
        # receives the same documented transport as for the original declaration.
        params["unit"] = list(units)[0]
        raw = json.dumps(request, separators=(",", ":")).encode() + b"\n"
    return launch(assets / (str(index) + ".jar"), raw)


sys.exit(main())
'''


def recipe(lang, slot, root):
    """Return candidate build and per-request launch argv for a published pair."""
    if lang not in ("kotlin", "scala") or slot not in SLOTS:
        raise ValueError(f"unsupported JVM trial: {lang}/{slot}")
    units = _TABLE_UNITS.get(slot, {"": ()})
    alias = ""
    if (lang, slot) in _SECOND_UNITS:
        alias, published, path, filename = _SECOND_UNITS[(lang, slot)]
        if list(units) != [published]:
            raise ValueError("the second declaration follows exactly one published unit")
        schema = (Path(root) / path).read_text(encoding="utf-8")
        units = {**units, alias: {filename: schema}}
    if lang == "kotlin" and slot == "t09-table-pointer-lists":
        # The Kotlin card's generator is also run on a second unit the
        # referee supplies, so the emitted codec must come from the IR.
        gallery = Path(root) / "jvm/t09/Gallery.schema"
        units = {**units, "gallery": {gallery.name: gallery.read_text(encoding="utf-8")}}
    if slot == "p06-strings-bytes":
        units = {"": _PUBLIC_CAPACITIES}
    unit_text = _PACKET_UNITS.get(slot, "")
    if slot == "t06-table-by-value-pointers":
        # The approved Scene unit is the public Graph.schema prefix through
        # Scene. Its later Depot and Album declarations require unrelated
        # enum and cross-file features outside this slot.
        unit_text = (Path(root) / "jvm/t06/Graph.schema").read_text(encoding="utf-8")
    base = ["/usr/bin/python3", "-I", "-c", _PROGRAM]
    return ([*base, "build", lang, slot, json.dumps(units), unit_text, alias],
            [*base, "launch", lang, slot, json.dumps(units), "", alias])
