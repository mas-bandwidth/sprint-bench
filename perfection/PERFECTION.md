# Perfection

Written by `python3 perfection/check.py build` from the evidence in this repository; `check` fails when a record and its evidence disagree. The bar is in `perfection/README.md`.

- cards considered: 174
- **perfected: 0**
- **approved (three reviews on the exact revision + development proof): 0**
- three passing reviews, proof pending: 0
- batch 1 (agreed selection): 10 to admit once proved, 0 approved so far; 1 held

| card | rank | rev | proved | isolation | completable | stella | johnny | rowan | emma | defects | approved | perfected |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c2/128-bit-integers-and-fixed-point [batch 1: admit] | 75 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| c2/constants-enums-and-flags [batch 1: admit] | 11 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted; johnny's pass is relayed, not yet in that reviewer's own record |  |
| c2/floats-and-compressed-floats | 55 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| c2/integer-bits | 39 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| c2/packet-arrays | 29 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| c2/packet-structs-and-unions | 89 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| c2/ranged-integers |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| c2/strings-and-bytes |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| c2/table-scalars | 5 | 3 | open | open | pass | fix | pass | none | none | 1 |  |  |
| c2/table-strings-and-bytes | 72 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| cpp2/128-bit-integers-and-fixed-point |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| cpp2/constants-enums-and-flags |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| cpp2/floats-and-compressed-floats |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| cpp2/integer-bits | 3 | 2 | open | open | pass | fix | pass | none | none | 1 |  |  |
| cpp2/packet-arrays | 27 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| cpp2/packet-structs-and-unions | 65 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| cpp2/ranged-integers | 91 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| cpp2/strings-and-bytes |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| cpp2/table-scalars | 47 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| cpp2/table-strings-and-bytes |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| csharp2/128-bit-integers-and-fixed-point |  | 2 | open | open | pass | none | pass | none | none | 1 |  |  |
| csharp2/constants-enums-and-flags |  | 2 | open | open | pass | none | pass | none | none | 1 |  |  |
| csharp2/floats-and-compressed-floats |  | 1 | open | open | pass | none | pass | none | none | 1 |  |  |
| csharp2/integer-bits | 8 | 2 | open | open | pass | fix | pass | pass-pending-rereview | none | 2 |  |  |
| csharp2/packet-arrays |  | 2 | open | open | pass | none | pass | none | none | 1 |  |  |
| csharp2/packet-structs-and-unions |  | 2 | open | open | pass | none | pass | none | none | 1 |  |  |
| csharp2/ranged-integers | 68 | 1 | open | open | pass | fix | pass | none | none | 2 |  |  |
| csharp2/strings-and-bytes |  | 1 | open | open | pass | none | fix | none | none | 2 |  |  |
| csharp2/table-scalars |  | 2 | open | open | pass | none | pass | none | none | 1 |  |  |
| csharp2/table-strings-and-bytes |  | 2 | open | open | pass | none | pass | none | none | 1 |  |  |
| gdscript/floats-and-compressed-floats | 63 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| gdscript/integer-bits |  | 1 | open | open | pass | none | fix | none | none | 1 |  |  |
| gdscript/ranged-integers | 80 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| gdscript/strings-and-bytes | 50 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| gdscript/table-blobs | 93 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| gdscript/table-by-value-pointers |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| gdscript/table-fixed-and-counted-arrays | 4 | 2 | open | open | open | fix | none | none | none | 1 |  |  |
| gdscript/table-pointer-lists |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| gdscript/table-scalars | 35 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| gdscript/table-strings-and-bytes |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| gdscript/table-unbounded-lists | 17 | 2 | open | open | open | fix | none | none | none | 1 |  |  |
| go2/128-bit-integers-and-fixed-point [batch 1: admit] | 56 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| go2/constants-enums-and-flags |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| go2/floats-and-compressed-floats |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| go2/integer-bits | 16 | 3 | open | open | pass | fix | pass | none | none | 1 |  |  |
| go2/packet-arrays | 23 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| go2/packet-structs-and-unions | 70 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| go2/ranged-integers | 94 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| go2/strings-and-bytes | 42 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| go2/table-scalars | 34 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| go2/table-strings-and-bytes | 85 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| goose2/128-bit-integers-and-fixed-point [batch 1: hold] | 71 | 1 | open | open | pass (suspect) | pass | pass | fix | none | 3 |  |  |
| goose2/constants-enums-and-flags [batch 1: admit] | 20 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none | 1 | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| goose2/floats-and-compressed-floats | 1 | 2 | open | open | open | fix | none | none | none | 1 |  |  |
| goose2/integer-bits |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| goose2/packet-arrays |  | 1 | open | open | pass | none | pass | none | none | 1 |  |  |
| goose2/packet-structs-and-unions | 36 | 1 | open | open | pass | fix | pass | none | none | 2 |  |  |
| goose2/ranged-integers | 62 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| goose2/strings-and-bytes |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| goose2/table-scalars | 53 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| goose2/table-strings-and-bytes | 95 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| java2/128-bit-integers-and-fixed-point |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| java2/constants-enums-and-flags |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| java2/floats-and-compressed-floats |  | 1 | open | open | pass | none | fix | none | none | 1 |  |  |
| java2/integer-bits |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| java2/packet-arrays |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| java2/packet-structs-and-unions |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| java2/ranged-integers |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| java2/strings-and-bytes | 57 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| java2/table-scalars | 18 | 4 | open | open | open | fix | none | none | none | 1 |  |  |
| java2/table-strings-and-bytes |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| js2/128-bit-integers-and-fixed-point |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| js2/constants-enums-and-flags |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| js2/floats-and-compressed-floats | 30 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| js2/integer-bits | 21 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| js2/packet-arrays |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| js2/packet-structs-and-unions | 59 | 2 | open | open | pass | fix | pass | none | none | 1 |  |  |
| js2/ranged-integers |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| js2/strings-and-bytes | 90 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| js2/table-scalars |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| js2/table-strings-and-bytes |  | 2 | open | open | pass | none | pass | none | none |  |  |  |
| kotlin/block-form | 96 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| kotlin/floats-and-compressed-floats | 83 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| kotlin/integer-bits |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| kotlin/ranged-integers | 64 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| kotlin/strings-and-bytes |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| kotlin/table-blobs | 15 | 1 | open | open | open | pass | fix | fix | none | 2 |  |  |
| kotlin/table-by-value-pointers | 41 | 1 | open | open | open | pass | fix | fix | none | 2 |  |  |
| kotlin/table-fixed-and-counted-arrays | 51 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| kotlin/table-pointer-lists [batch 1: admit] | 74 | 1 | pass | pass | open | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted; johnny's pass is relayed, not yet in that reviewer's own record |  |
| kotlin/table-scalars | 33 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| kotlin/table-strings-and-bytes | 12 | 3 | open | open | open | fix | none | none | none | 1 |  |  |
| kotlin/table-unbounded-lists |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| lobster2/128-bit-integers-and-fixed-point | 14 | 1 | open | open | pass | pass | fix | pass-pending-rereview | none | 2 |  |  |
| lobster2/constants-enums-and-flags |  | 1 | open | open | pass | none | fix | none | none | 2 |  |  |
| lobster2/floats-and-compressed-floats |  | 1 | open | open | pass | none | fix | none | none | 1 |  |  |
| lobster2/integer-bits |  | 1 | open | open | pass | none | fix | none | none | 1 |  |  |
| lobster2/packet-arrays | 76 | 1 | open | open | pass | fix | fix | none | none | 3 |  |  |
| lobster2/packet-structs-and-unions | 37 | 1 | open | open | pass | fix | fix | none | none | 3 |  |  |
| lobster2/ranged-integers | 61 | 1 | open | open | pass | fix | fix | none | none | 2 |  |  |
| lobster2/strings-and-bytes | 87 | 1 | open | open | pass | fix | fix | none | none | 2 |  |  |
| lobster2/table-scalars | 46 | 1 | open | open | pass | fix | fix | none | none | 3 |  |  |
| lobster2/table-strings-and-bytes | 28 | 1 | open | open | pass | fix | fix | none | none | 3 |  |  |
| lua2/128-bit-integers-and-fixed-point [batch 1: admit] | 86 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| lua2/constants-enums-and-flags |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| lua2/floats-and-compressed-floats | 78 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| lua2/integer-bits |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| lua2/packet-arrays | 40 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| lua2/packet-structs-and-unions |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| lua2/ranged-integers | 24 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| lua2/strings-and-bytes |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| lua2/table-scalars | 7 | 3 | open | open | pass | fix | pass | pass-pending-rereview | none | 1 |  |  |
| lua2/table-strings-and-bytes | 52 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| moo2/128-bit-integers-and-fixed-point |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| moo2/constants-enums-and-flags |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| moo2/floats-and-compressed-floats |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| moo2/integer-bits |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| moo2/packet-arrays |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| moo2/packet-structs-and-unions | 38 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| moo2/ranged-integers |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| moo2/strings-and-bytes | 58 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| moo2/table-scalars | 6 | 2 | open | open | pass | fix | pass | fix | none | 2 |  |  |
| moo2/table-strings-and-bytes | 82 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| odin/block-form | 66 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| odin/cook-form | 84 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| odin/floats-and-compressed-floats | 13 | 2 | open | open | open | fix | fix | none | none | 2 |  |  |
| odin/integer-bits |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| odin/ranged-integers | 49 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| odin/strings-and-bytes |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| odin/table-blobs |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| odin/table-by-value-pointers |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| odin/table-fixed-and-counted-arrays | 32 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| odin/table-scalars |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| python2/128-bit-integers-and-fixed-point [batch 1: admit] | 48 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| python2/constants-enums-and-flags [batch 1: admit] | 26 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| python2/floats-and-compressed-floats |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| python2/integer-bits | 79 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| python2/packet-arrays |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| python2/packet-structs-and-unions | 22 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| python2/ranged-integers | 67 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| python2/strings-and-bytes |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| python2/table-scalars |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| python2/table-strings-and-bytes |  | 1 | open | open | pass | none | fix | none | none | 1 |  |  |
| rust2/128-bit-integers-and-fixed-point [batch 1: admit] | 77 | 1 | pass | open | pass | pass | pass | pass-pending-rereview | none | 1 | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| rust2/constants-enums-and-flags |  | 1 | open | open | pass | none | pass | none | none | 1 |  |  |
| rust2/floats-and-compressed-floats |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| rust2/integer-bits |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| rust2/packet-arrays | 10 | 2 | open | open | pass | fix | pass | pass-pending-rereview | none | 2 |  |  |
| rust2/packet-structs-and-unions | 43 | 1 | open | open | pass | fix | pass | none | none | 2 |  |  |
| rust2/ranged-integers |  | 1 | open | open | pass | none | pass | none | none |  |  |  |
| rust2/strings-and-bytes | 60 | 1 | open | open | pass | fix | pass | none | none | 1 |  |  |
| rust2/table-scalars | 88 | 1 | open | open | pass | fix | pass | none | none | 2 |  |  |
| rust2/table-strings-and-bytes | 25 | 1 | open | open | pass | fix | pass | none | none | 2 |  |  |
| scala/block-form |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| scala/fixed-form-core | 81 | 1 | open | open | open | fix | none | none | none | 1 |  |  |
| scala/floats-and-compressed-floats | 19 | 1 | open | open | open | fix | none | none | none | 1 |  |  |
| scala/integer-bits [batch 1: admit] | 31 | 1 | pass | open | open | pass | pass | pass-pending-rereview | none |  | ; approved on the first-pass reviews and proof; Rowan re-review (adversarial-v2) pending: not counted |  |
| scala/ranged-integers | 54 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| scala/strings-and-bytes |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| scala/table-blobs | 44 | 1 | open | open | open | pass | fix | fix | none | 2 |  |  |
| scala/table-pointer-lists | 69 | 1 | open | open | open | pass | pass | pass-pending-rereview | none |  | ; johnny's pass is relayed, not yet in that reviewer's own record |  |
| scala/table-scalars | 2 | 2 | open | open | open | fix | none | none | none | 1 |  |  |
| scala/table-strings-and-bytes |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| scala/table-unbounded-lists | 92 | 1 | open | open | open | fix | fix | none | none | 2 |  |  |
| zig/block-form |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| zig/cook-form |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
| zig/fixed-form-core |  | 2 | open | open | open | none | pass | none | none |  |  |  |
| zig/floats-and-compressed-floats | 45 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| zig/integer-bits |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| zig/ranged-integers |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| zig/strings-and-bytes | 9 | 2 | open | open | open | fix | pass | none | none | 1 |  |  |
| zig/table-fixed-and-counted-arrays | 73 | 1 | open | open | open | fix | pass | none | none | 1 |  |  |
| zig/table-scalars |  | 1 | open | open | open | none | pass | none | none |  |  |  |
| zig/table-unbounded-lists |  | 1 | open | open | open | none | fix | none | none | 1 |  |  |
