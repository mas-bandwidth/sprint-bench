---
language: python2
feature: ranged integers
slot: p03-ranged-int
base: 711a162d8021ad1486f554f8e95c0af52dabac31
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-03576c50-6771-4e4a-9335-fc23303a4a7a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 351541df845a12f78d6d2c01d1467b8b0aa3cf3ce0daa7c3aa6b75aaaf0d871b
---
tier: pro
BASE: 711a162d8021ad1486f554f8e95c0af52dabac31
PATHS: internal/codegen/python2/slot_p03-ranged-int.go, internal/codegen/python2/runtime/slot_p03-ranged-int.py, internal/codegen/python2/slot_p03-ranged-int_test.go, compiler/carries_python2_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P03RangedInt(|NegativeControl)$" ./internal/codegen/python2/
DONE-WHEN: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P03RangedInt(|NegativeControl)$" ./internal/codegen/python2/
TAGS: lang=python2 slot=p03-ranged-int surface=packet wave=secondary base_sha=711a162d8021ad1486f554f8e95c0af52dabac31

# python2-p03-ranged-int

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `python2` target is a Go generator under `internal/codegen/python2` (behind the build tag `schema_leg_python2`) with pre-wired slot stubs. This card fills the `p03-ranged-int` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 and `docs/PACKET-WIRE-ALGORITHM.md` §2.1 (`bits_required`), §2.4 (`PUT_RANGED`), §3.2 (`GET_RANGED`); the oracle rules are §6.

- `bits_required = 0` iff `min == max`, else `bitlen(max - min)` computed as an unsigned 64-bit span.
- Write the offset `unsigned(value) - unsigned(min)` (mod 2^64) in `bits_required` bits, LSB-first, wider than 32 bits as 32-bit groups low group first (`PUT_GROUPS32`).
- A read refuses iff `offset > unsigned(max) - unsigned(min)`; reject, never clamp. A write refuses a value outside `[min, max]`.
- Work in the unsigned domain end to end: ranges crossing zero, spans above 2^31 and the full signed 64-bit span `[-2^63, 2^63-1]` (64 bits). A singleton range (`min == max`) costs zero bits, and a read from an exhausted or failed stream still refuses.
- A whole packet ends per §3 (END): the final byte's unused high bits must be zero and no whole byte may follow the last field.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/python2/python2.go` (a shared file, outside PATHS) refuses every signed, ranged or defaulted field in `refuseField`, and the slot hook takes no `ir.Unit`, so this card cannot make `schema generate --lang python2` emit a ranged field. Do not try, and do not edit `python2.go`. The generated `write_<name>`/`read_<name>` API that `docs/PORT-PYTHON2.md` describes is therefore not part of this card. `Generate` does copy every `runtime/slot_*.py` file into each emitted unit beside `_schema_runtime.py`, so the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/python2/runtime/slot_p03-ranged-int.py`: the ranged-int codec, with the trial functions below. The referee loads this one file by path (`importlib` `SourceFileLoader`) with nothing beside it, so it must use the Python standard library only and must not import `_schema_runtime`. It must also still run cleanly as a script (`TestRuntimeSlotStubs` runs every slot file with `python3 <file>`). For multi-field packets such as `bench_ints` you may add helpers that read or write one field at a bit cursor; they may take a `PacketReader`/`PacketWriter` object passed in by the caller (its `get_value(n)`, `put_value(value, n)`, `bits_read`, `end()` and `finish()` are in `internal/codegen/python2/runtime.py`) as long as the file does not import it.
- `internal/codegen/python2/slot_p03-ranged-int.go` registers `Slot{Name: "p03-ranged-int", Hook: func() error}`. Nothing calls a slot hook at this base, so return `nil` from it (the slot is implemented by its runtime); keep the `registerSlot` call.
- `compiler/carries_python2_p03-ranged-int.go`: leave it without a registration. No carry key names a packet ranged int (the keys are the `carry*` constants in `compiler/carries.go`; `one-sided-range` is the table-field rule of `docs/SPEC-TABLES.md` §4.3, which this slot does not own), and registering one would claim a construct this card does not carry.
- `internal/codegen/python2/slot_p03-ranged-int_test.go`: replace both failing stubs. Use `python2run(t, files, main)` from `foundation_test.go` with `files` holding `_schema_runtime.py` (`Runtime()`), this slot's runtime file (read it from `slotRuntimeSources()["slot_p03-ranged-int.py"]`) and the fixtures; the file name has a hyphen, so `main.py` must load it with `importlib.machinery.SourceFileLoader`, not `import`. Print a marker and assert it in Go.

The two tests are `TestSlot_Python2_P03RangedInt` and `TestSlot_Python2_P03RangedIntNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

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

`TestSlot_Python2_P03RangedInt` must also prove these refusals through the same codec:
- an offset above the span: for `min = 1000, max = 1003` the packet `03` is offset 3 (value 1003) but for `min = 1000, max = 1002` it is above the span of 2 and refuses; likewise f0's byte `ff` (offset 255 > span 200);
- a truncated packet (the first 13 bytes of `bench_ints.bin`) refuses;
- nonzero padding (`bench_ints.bin` with bit 7 of its last byte set) refuses;
- a trailing whole byte (`bench_ints.bin` plus one `00` byte) refuses;
- a singleton range refuses any non-empty packet, and a write of a value outside `[min, max]` refuses.

`TestSlot_Python2_P03RangedIntNegativeControl`: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `ff` (f0's offset becomes 255, above its span of 200), and require the read of that copy to refuse at f0, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)
The referee runs `python3 -B driver.py <path to slot_p03-ranged-int.py>` under Python 3.11.18, one request per process, and calls two module-level functions:
- `encode(lo: int, hi: int, value: int)` returns `("ok", lowercase_hex_str, bits_int)`, or `("range",)` if `lo > hi`, `value < lo` or `value > hi`.
- `decode(lo: int, hi: int, raw_bytes: bytes)` returns `("ok", decoded_int, bits_int)`, or `("wire",)` if `lo > hi`, `len(raw_bytes) != (bits_req + 7) // 8` (so any non-empty input when `lo == hi`), the unused high bits of the final byte are not zero, or `offset > hi - lo`.
Return exactly these tuples (Python `int`, never `bool`) and never raise: an exception, a missing function or any other return shape is a failed case. `bits_int` is `bits_required`; `lowercase_hex_str` is the whole packet (empty for a singleton).

## PUBLIC TEXT

Describe the technical change only: the ranged-int codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
