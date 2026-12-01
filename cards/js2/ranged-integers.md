---
language: js2
feature: ranged integers
slot: p03-ranged-int
base: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-f418938f-d440-495a-884d-3d0ce0d4e90e
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
PATHS: internal/codegen/js2/slot_p03-ranged-int.go, internal/codegen/js2/runtime/slot_p03-ranged-int.mjs, internal/codegen/js2/slot_p03-ranged-int_test.go, compiler/carries_js2_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P03RangedInt(|NegativeControl)$" ./internal/codegen/js2/
DONE-WHEN: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P03RangedInt(|NegativeControl)$" ./internal/codegen/js2/
TAGS: lang=js2 slot=p03-ranged-int surface=packet wave=secondary base_sha=3096874ffc05f4fdf71ba0d43c465a8165e17b71

# js2-p03-ranged-int

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `js2` target is a Go generator under `internal/codegen/js2` (behind the build tag `schema_leg_js2`) with pre-wired slot stubs. This card fills the `p03-ranged-int` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 and `docs/PACKET-WIRE-ALGORITHM.md` §2.1 (`bits_required`), §2.4 (`PUT_RANGED`), §3.2 (`GET_RANGED`); the oracle rules are §6.

- `bits_required = 0` iff `min == max`, else `bitlen(max - min)` computed as an unsigned 64-bit span.
- Write the offset `unsigned(value) - unsigned(min)` (mod 2^64) in `bits_required` bits, LSB-first, wider than 32 bits as 32-bit groups low group first (`PUT_GROUPS32`).
- A read refuses iff `offset > unsigned(max) - unsigned(min)`; reject, never clamp. A write refuses a value outside `[min, max]`.
- Work in the unsigned domain end to end: ranges crossing zero, spans above 2^31 and the full signed 64-bit span `[-2^63, 2^63-1]` (64 bits). A singleton range (`min == max`) costs zero bits, and a read from an exhausted or failed stream still refuses.
- A whole packet ends per §3 (END): the final byte's unused high bits must be zero and no whole byte may follow the last field.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/js2/js2.go` (a shared file, outside PATHS) refuses every signed or ranged field in `classifyField`, so this card cannot make `schema generate --lang js2` emit a ranged field. Do not try, and do not edit `js2.go`. The generated `Write<Name>`/`Read<Name>` API that `docs/PORT-JS2.md` describes is not part of this card; the runtime module is what this card delivers.

## THE TASK

- `internal/codegen/js2/runtime/slot_p03-ranged-int.mjs`: an ES module exporting the trial functions below. Two consumers load it differently, and it must work for both: the referee imports this one file by itself (no `runtime.mjs` beside it), so it must not import anything; and `RuntimeSource()` (`runtime.go`) appends every `runtime/slot_*.mjs` verbatim to `runtime.mjs`, so its top-level names must not collide with `runtime.mjs`'s (`Refused`, `InvalidValue`, `BitWriter`, `BitReader`, `LEB128_MAX_BYTES`, `FNV_OFFSET`, `FNV_PRIME`, `ID_TABLE_MAX`, the exported helpers) or with another slot's. Keep the existing `js2SlotP03RangedInt` export or replace it, but do not leave it claiming `implemented: false`. For multi-field packets such as `bench_ints`, export helpers that read or write one field at a bit cursor the module keeps itself.
- `internal/codegen/js2/slot_p03-ranged-int.go` declares `var slotP03RangedInt = slotHook("p03-ranged-int")`, a named marker that `slots.go`'s `slots` list references. It is not a function and nothing calls it with a unit; keep the identifier and its type unchanged (you may leave the file as it is).
- `compiler/carries_js2_p03-ranged-int.go`: leave it without a registration. No carry key names a packet ranged int (the keys are the `carry*` constants in `compiler/carries.go`; `one-sided-range` is the table-field rule of `docs/SPEC-TABLES.md` §4.3, which this slot does not own), and registering one would claim a construct this card does not carry.
- `internal/codegen/js2/slot_p03-ranged-int_test.go`: replace both failing stubs. Use `js2run(t, files, "main.mjs")` from `foundation_test.go`; it writes `RuntimeSource()` as `runtime.mjs`, so `main.mjs` imports this slot's exports from `"./runtime.mjs"`. Read fixtures with `fixtureHex`/`fixtureBits` (paths relative to the repository root, e.g. `testdata/wire/bench_ints.bin`) and pass them in; assert the output in Go.

The two tests are `TestSlot_Js2_P03RangedInt` and `TestSlot_Js2_P03RangedIntNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

`testdata/wire/bench_ints.bin` (14 bytes; `testdata/wire/bench_ints.bits` holds `110`) is one packet of ten ranged `int32` fields, written in this order with these ranges (its schema file is not in this tree, and this card does not generate code from a schema: the vectors exercise the slot's runtime codec directly):

| field | min | max | bits | value in the golden |
|---|---|---|---|---|
| f0 | -100 | 100 | 8 | -37 |
| f1 | 0 | 65535 | 16 | 12345 |
| f2 | -1000000 | 1000000 | 21 | 987654 |
| f3 | 0 | 3 | 2 | 2 |
| f4 | -15 | 15 | 5 | -15 |
| f5 | 0 | 1000 | 10 | 777 |
| f6 | -2048 | 2047 | 12 | -2048 |
| f7 | 0 | 255 | 8 | 200 |
| f8 | -600000 | 600000 | 21 | -543210 |
| f9 | 0 | 100 | 7 | 99 |

Reading the golden field by field with those ranges (LSB-first, declaration order) must give exactly those ten values, consume 110 bits and pass the packet end (the last byte carries two zero padding bits); writing the ten values must reproduce the 14 bytes exactly. Assert every field value, the bit count and the bytes; a test that only copies bytes proves nothing. Read the `.bin` and `.bits` files from the repository at test time (the test may hand their bytes to the code under test); do not hard-code them in the implementation.

`examples/Types.schema` and `examples/Degenerate.schema` are not vectors for this card: they need constructs owned by slots that have not landed at this base, and `Degenerate.schema` declares no ranged field.

Single-field worked examples (`bytes` is the whole packet, lowercase hex):

| min | max | value | bits | bytes |
|---|---|---|---|---|
| 1000 | 1003 | 1002 | 2 | `02` |
| -9 | -2 | -2 | 3 | `07` |
| -3000000000 | 3000000000 | 123 | 33 | `7b5ed0b200` |
| -9223372036854775808 | 9223372036854775807 | 0 | 64 | `0000000000000080` |
| -9223372036854775808 | 9223372036854775807 | -1 | 64 | `ffffffffffffff7f` |
| 42 | 42 | 42 | 0 | (empty) |


## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Js2_P03RangedInt` must also prove these refusals through the same codec:
- an offset above the span: for `min = 1000, max = 1003` the packet `03` is offset 3 (value 1003) but for `min = 1000, max = 1002` it is above the span of 2 and refuses; likewise f0's byte `ff` (offset 255 > span 200);
- a truncated packet (the first 13 bytes of `bench_ints.bin`) refuses;
- nonzero padding (`bench_ints.bin` with bit 7 of its last byte set) refuses;
- a trailing whole byte (`bench_ints.bin` plus one `00` byte) refuses;
- a singleton range refuses any non-empty packet, and a write of a value outside `[min, max]` refuses.

`TestSlot_Js2_P03RangedIntNegativeControl`: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `ff` (f0's offset becomes 255, above its span of 200), and require the read of that copy to refuse at f0, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## TRIAL DRIVER CONTRACT (PUBLIC NODE ESM CALL SURFACE)
The referee runs `node driver.mjs <path to slot_p03-ranged-int.mjs>` (Node v26.7.0), which imports the module and calls:
- `export function encode(lo, hi, value)` (all `BigInt`) — returns `["ok", lowercaseHexString, bitsNumber]`, or `["range"]` if `hi < lo || value < lo || value > hi`.
- `export function decode(lo, hi, bytes)` (`lo`, `hi` `BigInt`; `bytes` a `Uint8Array`) — returns `["ok", decodedBigInt, bitsNumber]`, or `["wire"]` if `hi < lo`, `bytes.length !== Math.ceil(bitsReq / 8)` (so any non-empty input when `lo === hi`), the final byte's unused high bits are not zero, or `offset > hi - lo`.
`bitsNumber` is `bits_required` as a JS integer `Number`; the hex is the whole packet (empty for a singleton). Never throw: an exception or any other return shape is a failed case. LSB-first, never clamped.

## PUBLIC TEXT

Describe the technical change only: the ranged-int codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
