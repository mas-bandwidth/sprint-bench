---
language: python2
feature: constants enums and flags
slot: p01-const-enum-flags
base: 711a162d8021ad1486f554f8e95c0af52dabac31
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: add56a12a80d4cd0e7f0cb4bb9d3ddc1236ea15d353ba257a27144a8313c9cd6
canary: sprint-cards-17382336-4379-4802-9184-bb5433d0ff1e
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 711a162d8021ad1486f554f8e95c0af52dabac31
PATHS: internal/codegen/python2/slot_p01-const-enum-flags.go, internal/codegen/python2/runtime/slot_p01-const-enum-flags.py, internal/codegen/python2/slot_p01-const-enum-flags_test.go, compiler/carries_python2_p01-const-enum-flags.go
NEEDS: none
TEST: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/python2/
DONE-WHEN: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/python2/
TAGS: lang=python2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=711a162d8021ad1486f554f8e95c0af52dabac31

# python2-p01-const-enum-flags

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `python2` target is a Go generator under `internal/codegen/python2` (behind the build tag `schema_leg_python2`) with pre-wired slot stubs. This card fills the `p01-const-enum-flags` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.2 and §3.1 (`WRITE_ITEM`/`READ_ITEM`: the constant and reserved rows), §2.4 and §3.3 (`WRITE_SCALAR`/`READ_SCALAR`: the enum and flags rows) and §3 (`END`); packet-end rules are `docs/SPEC-CONFORMANCE.md` under "Packet end and the logical bit count".

The declaration is a single 13-bit packet, fields in declaration order, LSB-first with no padding between fields:

| field | width | wire rule |
|---|---|---|
| constant | 3 bits | always the value 5 |
| reserved | 2 bits | always zero; a reader refuses a set bit |
| `state` enum | 3 bits | the ordinal: 0 is None, then the four named variants at 1..4; an ordinal past 4 is spare and refuses |
| `mask` flags | 5 bits | every pattern 0..31 is legal |

A whole packet ends per §3 (`END`): its length is exactly `ceil(13 / 8)` = 2 bytes, and the final byte's unused high bits (bits 13..15) must be zero.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/python2/python2.go` (a shared file, outside PATHS) refuses every field this packet needs in `refuseField`, and the slot hook takes no `ir.Unit`, so this card cannot make `schema generate --lang python2` emit the packet. Do not try, and do not edit `python2.go`. `Generate` does copy every `runtime/slot_*.py` file into each emitted unit beside `_schema_runtime.py`, so the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/python2/runtime/slot_p01-const-enum-flags.py`: the packet codec, with the trial function below. The referee loads this one file by path (`importlib` `SourceFileLoader`) with nothing beside it, so it must use the Python standard library only and must not import `_schema_runtime`. It must also still run cleanly as a script (`TestRuntimeSlotStubs` in `runtime_stubs_test.go` runs every slot file with `python3 <file>` and requires exactly 36 slot files, so add no new file under `runtime/`).
- `internal/codegen/python2/slot_p01-const-enum-flags.go` registers `Slot{Name: "p01-const-enum-flags", Hook: func() error}`. Nothing calls a slot hook at this base, so return `nil` from it (the slot is implemented by its runtime); keep the `registerSlot` call.
- `compiler/carries_python2_p01-const-enum-flags.go`: leave it without a registration (it is a `package compiler` file with only its build tag). Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/python2/slot_p01-const-enum-flags_test.go`: replace both failing stubs. Use `python2run(t, files, main)` from `foundation_test.go` with `files` holding `_schema_runtime.py` (`runtimeFile()`), this slot's runtime file (read it from `slotRuntimeSources()["slot_p01-const-enum-flags.py"]`). The file name has a hyphen, so `main.py` must load it with `importlib.machinery.SourceFileLoader`, not `import`. `python2run` fails the test on a nonzero exit, so print a marker and assert it in Go.

The two tests are `TestSlot_Python2_P01ConstEnumFlags` and `TestSlot_Python2_P01ConstEnumFlagsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- `encode` of state 0, mask 0 is the packet `0500` (13 bits): the constant 5 in the low 3 bits and zero everywhere else.
- `decode` of `0500` gives state 0, mask 0 and 13 bits.
- The largest packet is state 4, mask 31: `encode` gives `851f` and `decode` returns state 4, mask 31.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Python2_P01ConstEnumFlags` must also prove these refusals through the same codec:

- a wrong constant: `decode` of `0400` refuses;
- a set reserved bit: `decode` of `0d00` refuses;
- a spare enum ordinal: `decode` of `a500` (state 5) refuses;
- a wrong packet length: `decode` of `05` (one byte) or of `050000` (three bytes) refuses;
- nonzero terminal padding: `decode` of `0520` refuses;
- an out-of-domain writer argument: `encode` of state 5, of mask 32, or of a negative value refuses.

`TestSlot_Python2_P01ConstEnumFlagsNegativeControl`: take the valid packet `0500` in memory, set one reserved bit (giving `0d00`), and require the read of the modified packet to refuse, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `wire` for a malformed packet (wrong constant, set reserved bit, spare enum ordinal, wrong packet length, nonzero terminal padding) and `invalid_value` for an out-of-domain writer argument.

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee runs `python3 -B driver.py <path to slot_p01-const-enum-flags.py> ...` under Python 3.11 or newer, one request per process. The tokens arrive as argv and as a matching line on stdin. The module exposes one function:

- `run(tokens: list[str]) -> str` returns the reply text without its newline. Requests and replies:
  - `encode Sample STATE MASK` (STATE the enum ordinal 0..4, MASK the flags value 0..31, both canonical decimal) returns `ok 13 HEX`;
  - `decode Sample HEX` (HEX lowercase hexadecimal, a hyphen for zero bytes) returns `ok 13 STATE MASK`;
  - a malformed packet returns `refuse wire`; an out-of-domain writer argument returns `refuse invalid_value`.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the constants/enum/flags codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
