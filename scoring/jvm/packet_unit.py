"""Build a public packet unit from the layouts requested by the scored observations."""
from compare_cases import InfrastructureError, parse

PROBE = [("bits9", "bits", 9), ("bits33", "bits", 33), ("bits64", "bits", 64),
         ("uint32", "uint", 32), ("uint64", "uint", 64)]


def prepare(slot, ledger, build):
    declarations = {}
    for payload, _ in ledger:
        params = parse(payload)["params"]
        if slot == "p02-int-bits":
            schema = params["schema"]
            shape = [(f["name"], f["kind"], int(f["width"])) for f in schema["fields"]]
            if shape != PROBE or schema.get("type") != "ProbeBits":
                raise InfrastructureError("unapproved ProbeBits layout")
            fields = [f"{name} bits({width})" if kind == "bits" else
                      f"{name} uint{width} | min = 0, max = {(1 << width)-1}"
                      for name, kind, width in shape]
            # Use schema field names from the public unit; the protocol names observations by width.
            names = ["small", "boundary", "wide", "sensor", "nonce"]
            declarations["ProbeBits"] = [n + " " + f.split(" ", 1)[1] for n, f in zip(names, fields)]
        elif slot == "p04-floats-compressed":
            layout = params["layout"]
            if layout in ("float32", "float64") and params == {"layout": layout}:
                declarations[layout.capitalize()] = ["value " + layout]
            elif params == {"layout":"compressed_float", "min":"0", "max":"10", "resolution":"0.1"}:
                # Decimal and binary32 division both give a ceiling of 100 for this triple.
                declarations["Compressed"] = ["value float32 | min = 0, max = 10, resolution = 0.1"]
            else:
                raise InfrastructureError("unqualified p04 layout or step count")
        else:
            kind = params["layout"]
            cap = int(params["max"])
            if kind not in ("string", "bytes") or not 1 <= cap <= 65535:
                raise InfrastructureError("unsupported bounded payload")
            declarations[kind.capitalize()+str(cap)] = [f"payload {kind}({cap})"]
    unit = build / "unit"
    unit.mkdir()
    (unit / "Trial.schema").write_text("package trial\n" + "".join(
        f"type {name}\n{{\n" + "\n".join(fields) + "\n}\n" for name, fields in declarations.items()))
