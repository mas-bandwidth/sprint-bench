"""Odin F03 generator cases. Derive typed metadata from the input declarations.

The declarations below encode the field order, native scalar types and array
bounds of schema's public blockdemo and Shelf units. The trial compiles and
reads the submitted Odin declarations. The parent independently lays out the
same units using the field ABI (SPEC-TABLES §19).
"""
import ctypes
import re


UNITS = {
    "blockdemo": """
table PaddedRow tag:uint8 value:float64 flag:bool id:uint32 label:string(15) slots:[4]uint16 teams:[4]uint8 counter:?int32
table PaddedFrame marker:uint8 stamp:uint64 rows:[..64]PaddedRow blob:bytes(12)
type RenderVector3 x:float64 y:float64 z:float64
type RenderQuaternion x:float64 y:float64 z:float64 w:float64
table RenderFrame version:uint64 cameras:[..1]RenderCamera ships:[..4096]RenderShip turrets:[..1024]RenderTurret missiles:[..4096]RenderMissile dynamic_props:[..4096]RenderDynamicProp static_props:[..20000]RenderStaticProp cosmetic_props:[..8192]RenderCosmeticProp lasers:[..32000]RenderLaser explosions:[..32000]RenderExplosion
table RenderCamera position:RenderVector3 rotation:RenderQuaternion camera_id:uint32 camera_type:uint32 target_object_id:uint32 fov:float32
table RenderShip position:RenderVector3 rotation:RenderQuaternion flags:uint64 object_id:uint32 target_object_id:uint32 thrust:float32 object_sequence:uint8 ship_type:uint8 team:uint8 has_target_lock:bool predicted_explode:bool
table RenderTurret rotation:RenderQuaternion flags:uint64 object_id:uint32 parent_object_id:uint32 turret_index:uint32 target_object_id:uint32 object_sequence:uint8 team:uint8 has_target_lock:bool
table RenderMissile position:RenderVector3 rotation:RenderQuaternion flags:uint64 object_id:uint32 object_sequence:uint8 missile_type:uint8 team:uint8
table RenderDynamicProp position:RenderVector3 rotation:RenderQuaternion flags:uint64 object_id:uint32 object_sequence:uint8 prop_type:uint8 team:uint8
table RenderStaticProp position:RenderVector3 rotation:RenderQuaternion scale:float64 flags:uint64 static_prop_id:uint32 prop_type:uint8 team:uint8
table RenderCosmeticProp position:RenderVector3 rotation:RenderQuaternion scale:float64 flags:uint64 cosmetic_prop_id:uint32 prop_sequence:uint8 prop_type:uint8 team:uint8
table RenderLaser start:RenderVector3 finish:RenderVector3 t:float64 laser_id:uint32 laser_type:uint8 team:uint8
table RenderExplosion position:RenderVector3 rotation:RenderQuaternion t:float64 explosion_id:uint32 parent_object_id:uint32 explosion_type:uint8 team:uint8
""",
    "shelf": """
table Bin weight:float32 code:uint16 full:bool
table Tag id:uint64
table Shelf level:uint16 bins:[..8]Bin depth:float64 tags:[..3]Tag
""",
    "empty": "",
}

SCALARS = {
    "bool": ctypes.c_uint8, "uint8": ctypes.c_uint8, "uint16": ctypes.c_uint16,
    "uint32": ctypes.c_uint32, "uint64": ctypes.c_uint64, "int32": ctypes.c_int32,
    "float32": ctypes.c_float, "float64": ctypes.c_double,
}


def applies(lang, slot):
    return lang == "odin" and slot == "f03-block-form"


def layouts(declarations):
    records = {}
    for line in declarations.splitlines():
        if line.strip():
            kind, name, *fields = line.split()
            records[name] = (kind, [tuple(field.split(":")) for field in fields])

    tables, arrays = [], []
    native_types = dict(SCALARS)

    def element(kind):
        if kind not in native_types:
            native_types[kind] = record(kind, projection=False)
        return native_types[kind]

    def record(name, projection):
        fields = []
        triples = []
        if projection:
            fields.append(("_prologue", ctypes.c_uint64 * 3))
        for field, kind in records[name][1]:
            if kind.startswith("[.."):
                count, elem = kind[3:].split("]")
                if projection:
                    fields.extend([(field, ctypes.c_uint64), (field + "_count", ctypes.c_uint32),
                                   (field + "_stride", ctypes.c_uint32)])
                    triples.append((field, ctypes.sizeof(element(elem)), int(count)))
                else:
                    fields.extend([(field, element(elem) * int(count)), (field + "_count", ctypes.c_int32)])
            elif kind.startswith("["):
                count, elem = kind[1:].split("]")
                fields.append((field, element(elem) * int(count)))
            elif kind.startswith("?"):
                fields.extend([(field, element(kind[1:])), (field + "_present", ctypes.c_uint8)])
            elif kind.startswith(("bytes(", "string(")):
                size = int(re.fullmatch(r"(?:bytes|string)\((\d+)\)", kind).group(1))
                fields.extend([(field, ctypes.c_uint8 * (size + int(kind.startswith("string")))),
                               (field + "_length", ctypes.c_int32)])
            else:
                fields.append((field, element(kind)))
        cls = type(name, (ctypes.Structure,), {"_fields_": fields})
        if projection:
            tables.append([name, ctypes.sizeof(cls)])
            for field, stride, bound in triples:
                arrays.append([name, field, getattr(cls, field).offset, stride, bound])
        return cls

    for name, (kind, _) in records.items():
        if kind == "table":
            record(name, projection=True)
    return {"hook_ok": True, "emitter_ok": True, "tables": sorted(tables), "arrays": sorted(arrays)}


def hook_rows(lang, slot):
    if not applies(lang, slot):
        raise ValueError("unsupported block-layout hook")
    return [
        {"request": {"v": 1, "slot": slot, "op": "observe-block-layout",
                     "params": {"unit": unit}, "input": {}},
         "expected": {"ok": True, "value": layouts(declarations)}}
        for unit, declarations in UNITS.items()
    ]
