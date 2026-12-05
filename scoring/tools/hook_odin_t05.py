"""Compile and observe the Odin T05 emitter against two checked units."""
from pathlib import Path

SLOT = "t05-table-blobs"
CHANGED = """package sample
table Asset {
    discarded uint32
    picture *bytes
}
table Inventory {
    entry *Asset
    blurb *string
}
"""


def applies(lang, slot):
    return (lang, slot) == ("odin", SLOT)


def hook_rows(lang, slot):
    if not applies(lang, slot):
        raise ValueError("unexpected Odin hook slot")
    assets = ["Asset.caption", "Asset.data", "Catalog.alias", "Catalog.note", "Catalog.thumb"]
    changed = ["Asset.picture", "Inventory.blurb"]
    rows = [
        ("observe-blob-hook", {"accepted": True, "nil_refused": True, "nil_source_refused": True}),
        ("observe-asset-members", {"count": len(assets), "names": assets}),
        ("observe-changed-members", {"count": len(changed), "names": changed}),
    ]
    return [
        {
            "request": {"v": 1, "slot": slot, "op": op, "params": {}, "input": {}},
            "expected": {"ok": True, "value": value},
        }
        for op, value in rows
    ]


def extend_build(build, root):
    folder = Path(root) / "odin" / "t05"
    build[2] += (folder / "build.sh").read_text()
    for name in ("export.go.in", "produce.go.in", "observe.odin", "route.py"):
        build.append((folder / name).read_text())
    build.append(CHANGED)
    return build, ["/usr/bin/python3", "-I", "./.trial-native/route.py"]
