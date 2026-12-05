"""Observe the compiled emitter's unit name for both F04 declarations."""
def applies(lang, slot):
    return (lang, slot) == ("odin", "f04-cook-form")

def hook_rows(lang, slot):
    return [
        {"request": {"v": 1, "slot": slot, "op": "generated-unit",
                     "params": {"unit": label}, "input": {}},
         "expected": {"ok": True, "value": {"unit": package}}}
        for label, package in (("original", "tabledemo"), ("alternate", "registercook"))
    ] + [{"request": {"v": 1, "slot": slot, "op": "slot-hook", "params": {}, "input": {}},
          "expected": {"ok": True, "value": {"accepts_unit": True, "rejects_missing_root": True,
                                           "exported_rejects_missing_root": True}}}]
