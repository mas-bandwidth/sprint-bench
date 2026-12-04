---
language: js2
feature: table scalars
slot: t01-table-scalars
base: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
schema: https://github.com/mas-bandwidth/schema
revision: 2
canary: sprint-cards-8c8af8f7-19c1-4def-8ca7-be1e81a2127b
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
PATHS: internal/codegen/js2/slot_t01-table-scalars.go, internal/codegen/js2/runtime/slot_t01-table-scalars.mjs, internal/codegen/js2/slot_t01-table-scalars_test.go, compiler/carries_js2_t01-table-scalars.go
NEEDS: none
TEST: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_T01TableScalars(|NegativeControl)$" ./internal/codegen/js2/
DONE-WHEN: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_T01TableScalars(|NegativeControl)$" ./internal/codegen/js2/
TAGS: lang=js2 slot=t01-table-scalars surface=table wave=secondary base_sha=3096874ffc05f4fdf71ba0d43c465a8165e17b71

# js2-t01-table-scalars

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `js2` target is a Go generator under `internal/codegen/js2` (behind the build tag `schema_leg_js2`) with pre-wired slot stubs. This card fills the `t01-table-scalars` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. The unit is `tables/t01pilot/Pilot.schema`:

```
table Pilot
{
    alpha int16 = -7    | min = -1000, max = 1000
    beta  int32 = 12345 | min = -100000, max = 100000
    gamma int64         | min = -10000000000, max = 10000000000
    delta uint16 = 400  | min = 0, max = 60000
}
```

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64. A reader accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening), applies the declared default to elided fields, and refuses a value outside its declared `min..max`. A natural number is canonical unsigned LEB128: minimal, at most 64 bits.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/js2/js2.go` (a shared file, outside PATHS) never calls a slot hook, so this card cannot make `schema generate --lang js2` emit this slot's construct. Do not try, and do not edit `js2.go`. The runtime file is what this card delivers.

## THE TASK

- `internal/codegen/js2/runtime/slot_t01-table-scalars.mjs`: an ES module exporting the trial function below. Two consumers load it differently, and it must work for both: the referee imports this one file by itself, so it must not import anything; and `RuntimeSource()` (`runtime.go`) appends every `runtime/slot_*.mjs` verbatim to `runtime.mjs`, so its top-level names must not collide with `runtime.mjs`'s or with another slot's: prefix every top-level name with `t01`. Keep the existing `js2SlotT01TableScalars` export or replace it, but do not leave it claiming `implemented: false`.
- `internal/codegen/js2/slot_t01-table-scalars.go` declares the slot's pre-wired hook marker. It is not a function and nothing calls it with a unit; keep the identifier and its type unchanged (you may leave the file as it is).
- `compiler/carries_js2_t01-table-scalars.go`: leave it without a registration. Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/js2/slot_t01-table-scalars_test.go`: replace both failing stubs. Use `js2run(t, files, "main.mjs", args...)` from `foundation_test.go`; it writes `RuntimeSource()` as `runtime.mjs`, so `main.mjs` imports this slot's exports from `"./runtime.mjs"`, and it returns node's combined output. Read fixtures with `fixtureHex`/`fixtureBits` where the card names them and pass them to `main.mjs` as arguments; assert the output in Go. Print every verdict, refusals included, on stdout with exit 0, and keep `main.mjs`'s stderr quiet.

The two tests are `TestSlot_Js2_T01TableScalars` and `TestSlot_Js2_T01TableScalarsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- The all-defaults record encodes through `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with every field off its default round-trips: decoding its packet reports all four values, and encoding those values reproduces the packet byte for byte.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Js2_T01TableScalars` must also prove refusals through the same codec; every damaged frame refuses as `wire_damaged`:

- a truncated packet (the defaults packet without its last byte);
- a wrong form byte, a missing or trailing id count, or a duplicate field id;
- a stored value outside its field's declared range (an `alpha` of 1001 on the wire);
- an unknown kind byte, or a stored kind from the wrong integer family;
- an encode argument outside its domain (an `alpha` of 1001, or a missing or misspelled field token).

`TestSlot_Js2_T01TableScalarsNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to refuse or land on different values than the unmodified packet, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

The one refusal token is `wire_damaged`, for every damaged frame and every out-of-domain encode argument these rules cover.

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee runs `node driver.mjs <path to slot_t01-table-scalars.mjs> ...` (Node v26), one request per process. The tokens arrive as argv and as a matching line on stdin. The module exposes one function:

- `export function t01Run(tokens)` returns the reply text without its newline. Requests and success replies:
  - `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` returns `ok BITS HEX`;
  - `decode Pilot HEX` (lowercase hex, a hyphen for an empty packet) returns `ok alpha=INT beta=INT gamma=INT delta=INT`.
- Field tokens appear in the order shown, integers in canonical signed decimal. A successful write reports eight times the byte count as BITS. A refusal returns `refuse wire_damaged`.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the Form-1 scalar table codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
