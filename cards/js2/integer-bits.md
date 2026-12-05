---
language: js2
feature: integer bits
slot: p02-int-bits
base: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 5b01850f3b6be0a0e6bb9c83078cbe3f87ca026c5faa440093c63099ef4bba05
canary: sprint-cards-ba724158-507a-4497-8965-c696a077dc39
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
PATHS: internal/codegen/js2/slot_p02-int-bits.go, internal/codegen/js2/runtime/slot_p02-int-bits.mjs, internal/codegen/js2/slot_p02-int-bits_test.go, compiler/carries_js2_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P02IntBits(|NegativeControl)$" ./internal/codegen/js2/
DONE-WHEN: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P02IntBits(|NegativeControl)$" ./internal/codegen/js2/
TAGS: lang=js2 slot=p02-int-bits surface=packet wave=secondary base_sha=3096874ffc05f4fdf71ba0d43c465a8165e17b71

# js2-p02-int-bits

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `js2` target is a Go generator under `internal/codegen/js2` (behind the build tag `schema_leg_js2`) with pre-wired slot stubs. This card fills the `p02-int-bits` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (groups wider than 32), §2.4 (`WRITE_SCALAR`: `bits(N)`, bare `intN`/`uintN`, `bool`), §3 (`END`); the oracle rules are §6.

- A field of width `N` (`N` in `[1, 64]`) is exactly `N` raw bits, LSB-first in the stream, fields back to back in declaration order with no padding between them. A width wider than 32 is written as its low 32 bits first, then the remaining `N - 32` high bits (`PUT_VALUE`); a width of at most 32 is one `PUT_BITS`. `bits(N)`, bare `uintN` and `bool` (width 1) are all this one rule.
- Every pattern of `N` bits is a legal value: there is no range rule on read. A write refuses a value that does not fit its `N` bits (negative, or `>= 2^N`); it never truncates or masks.
- Exhaustion refuses: a read checks `bits_read + n <= 8 * num_bytes` before it takes the bits.
- The referee scores the conformance corpus's refusal tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` §3 (`END`, `GET_BITS`) says only `REFUSE` and names none: `past_end` (a read past the packet end, `bits.txt:154`), `trailing_data` (a whole byte left after the object, `end.txt:11`) and `nonzero_padding` (a set unused bit in the final byte, `end.txt:14`, or nonzero alignment padding, `string.txt:137`). A write of a value that does not fit its width is `value_out_of_range`: `value_out_of_range` (the corpus's token for a value off its declared range, e.g. `string.txt:121`, `compressed_float.txt:110`) is this card's contract name for that refusal in both directions, read and write; `docs/SPEC.md` §5.1 says only "refused" for it, and row 10's recommended `out_of_range`/`invalid_value` (for compressed and ranged floats) are not what the referee accepts. The end rule checks `trailing_data` before `nonzero_padding`.
- A whole packet ends per §3 (`END`): the final byte's unused high bits must be zero and no whole byte may follow the last field. The packet is `ceil(total_bits / 8)` bytes.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/js2/js2.go` (a shared file, outside PATHS) emits only `bool` and bare unsigned `uint8`/`uint16`/`uint32`/`uint64` packet fields; `classifyField` refuses `bits(N)` and every signed field, so this card cannot make `schema generate --lang js2` emit a `bits(N)` field. Do not try, and do not edit `js2.go`. The runtime module is what this card delivers.

## THE TASK

- `internal/codegen/js2/runtime/slot_p02-int-bits.mjs`: an ES module exporting the trial functions below. Two consumers load it differently, and it must work for both: the referee imports this one file by itself (no `runtime.mjs` beside it), so it must not import anything (write your own bit cursor in this file); and `RuntimeSource()` (`runtime.go`) appends every `runtime/slot_*.mjs` verbatim to `runtime.mjs`, so its top-level names must not collide with `runtime.mjs`'s (`Refused`, `InvalidValue`, `BitWriter`, `BitReader`, `LEB128_MAX_BYTES`, `FNV_OFFSET`, `FNV_PRIME`, `ID_TABLE_MAX`, the exported helpers) or with another slot's: prefix every top-level name with `p02` (another slot may export `encode`/`decode`). Keep the existing `js2SlotP02IntBits` export or replace it, but do not leave it claiming `implemented: false`.
- `internal/codegen/js2/slot_p02-int-bits.go` declares `var slotP02IntBits = slotHook("p02-int-bits")`, a named marker that `slots.go`'s `slots` list references. It is not a function and nothing calls it with a unit; keep the identifier and its type unchanged (you may leave the file as it is).
- `compiler/carries_js2_p02-int-bits.go`: leave it without a registration. No carry key names a packet integer (the keys are the `carry*` constants in `compiler/carries.go`), and registering one would claim a construct this card does not carry.
- `internal/codegen/js2/slot_p02-int-bits_test.go`: replace both failing stubs. Use `js2run(t, files, "main.mjs", args...)` from `foundation_test.go`; it writes `RuntimeSource()` as `runtime.mjs`, so `main.mjs` imports this slot's exports from `"./runtime.mjs"`, and it returns node's combined output. Read fixtures with `fixtureHex`/`fixtureBits` (paths relative to the repository root, e.g. `testdata/wire/probebits.bin`) and pass them to `main.mjs` as arguments; assert the output in Go. `fixtureHex` only reads repository paths: read a `t.TempDir()` copy with `os.ReadFile` and `hex.EncodeToString`. `js2run` calls `t.Fatalf` when node exits nonzero and returns stdout and stderr merged: print every verdict, refusals included, on stdout with exit 0, and keep `main.mjs`'s stderr quiet. How `main.mjs` receives its inputs and prints its results is yours to choose (a `BigInt` prints with `toString()`; `JSON.stringify` rejects it).

The two tests are `TestSlot_Js2_P02IntBits` and `TestSlot_Js2_P02IntBitsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the golden of the `ProbeBits` type in `examples/Wire.schema`: widths 9, 33, 64, 32, 64 in that order (`small bits(9)`, `boundary bits(33)`, `wide bits(64)`, and `sensor`/`nonce`, a `uint32` and a `uint64` whose declared range is their full width, so they are 32 and 64 raw bits). Decoding it must give exactly 511, 8589934591, 18364758544493064720, 4294967295, 18446744073709551615 and 202 bits; writing those values must reproduce the 26 bytes.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema). Decoding it with widths 7, 13, 23, 3, 32, 11, 19, 48 must give exactly 97, 5000, 1234567, 5, 3735928559, 1024, 333333, 280223976814164 and 156 bits; writing those values must reproduce the 20 bytes.

Assert every field value, the bit count and the bytes; a test that only copies bytes proves nothing. Read the `.bin` and `.bits` files at test time; do not hard-code them in the implementation.

Small worked examples (`bytes` is the whole packet, lowercase hex):

| widths | values | bits | bytes |
|---|---|---|---|
| 1 | 1 | 1 | `01` |
| 3, 5 | 5, 17 | 8 | `8d` |
| 33 | 4294967296 | 33 | `0000000001` |
| 64 | 1 | 64 | `0100000000000000` |

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Js2_P02IntBits` must also prove these refusals through the same codec:
- `past_end`: a truncated packet (`probebits.bin` without its last byte) on decode;
- `nonzero_padding`: `probebits.bin` with bit 7 of its last byte set (202 bits leave 6 unused high bits in the final byte) on decode;
- `trailing_data`: `probebits.bin` plus one `00` byte on decode;
- `value_out_of_range`: a write of a value that does not fit its width: `512` in `bits(9)`, `2^33` in `bits(33)`, `2^32` in a 32-bit field.

`TestSlot_Js2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, and require the read of that copy (widths 9, 33, 64, 32, 64) to refuse with `past_end`, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## TRIAL DRIVER CONTRACT (PUBLIC NODE ESM CALL SURFACE)
The referee runs `node driver.mjs <path to slot_p02-int-bits.mjs> ...` (Node v26), which imports the module and calls:
- `export function p02Encode(widths, values)` — `widths` an `Array` of integer `Number`s, each in `[1, 64]`; `values` an `Array` of `BigInt`s of the same length, each in `[0, 2^64 - 1]`. Returns `["ok", lowercaseHexString, bitsNumber]` (the whole packet and the total bit count, a JS integer `Number`), or `["value_out_of_range"]` if any value does not fit its width.
- `export function p02Decode(widths, bytes)` — `widths` as above; `bytes` a `Uint8Array`, the whole packet. Returns `["ok", valuesArray, bitsNumber]` (one unsigned value per width, each a `BigInt` or a safe-integer `Number`; `bitsNumber` the sum of the widths), or `["past_end"]` if `bytes.length < Math.ceil(sum / 8)`, `["trailing_data"]` if `bytes.length > Math.ceil(sum / 8)`, `["nonzero_padding"]` if the length is exact but the final byte's unused high bits are not zero.
Never throw: an exception or any other return shape is a failed case. LSB-first, low 32 bits first above 32, never masked or clamped.
The referee calls both functions with width lists other than the two public vectors (one field or many, any widths in `[1, 64]`), and for a refused packet it requires exactly the one token the rule above assigns to it: a different refusal token is a failed case.

## PUBLIC TEXT

Describe the technical change only: the integer-bits codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
