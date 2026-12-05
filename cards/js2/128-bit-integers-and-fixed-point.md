---
language: js2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
schema: https://github.com/mas-bandwidth/schema
revision: 4
canary: sprint-cards-15a1abf5-9dac-4f44-9166-9d3a0e19b6a7
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 86c95d4f972e57c3c7522f56140c59cef243132ec8e68266784c439a2b68f1a5
---
tier: pro
BASE: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
PATHS: internal/codegen/js2/slot_p05-int128-fixed.go, internal/codegen/js2/runtime/slot_p05-int128-fixed.mjs, internal/codegen/js2/slot_p05-int128-fixed_test.go, compiler/carries_js2_p05-int128-fixed.go
NEEDS: none
TEST: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/js2/
DONE-WHEN: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/js2/
TAGS: lang=js2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=3096874ffc05f4fdf71ba0d43c465a8165e17b71

# js2-p05-int128-fixed

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `js2` target is a Go generator under `internal/codegen/js2` (behind the build tag `schema_leg_js2`) with pre-wired slot stubs. This card fills the `p05-int128-fixed` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint128`, `int128`, `fixed(I,F)` and `ufixed(I,F)` rows), §4.6 (the equal-bound rule) and `docs/PACKET-WIRE-ALGORITHM.md` §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.1 (`bits_required`), §2.4 (`WRITE_SCALAR`) and §3 (`END`).

- A bare `uint128` is exactly 128 raw bits, little-endian: the value itself, no offset.
- A ranged `int128 | min = MIN, max = MAX` rides as the unsigned offset `value - MIN` in `bits_required(0, MAX - MIN)` bits: `bits_required` is the smallest bit count holding the span, and 0 bits when `MIN == MAX`. A read whose offset is above the span refuses; it never clamps.
- A `fixed(I,F)` or `ufixed(I,F)` field takes a raw scaled integer (the whole-unit value times `2^F`). With whole-unit bounds `MIN`/`MAX` the raw bounds are `MIN * 2^F` and `MAX * 2^F`, and the wire is the unsigned offset `raw - MIN * 2^F` in `bits_required(0, (MAX - MIN) * 2^F)` bits — the same ranged-offset encoding, at the scaled bounds. The declared storage width `I + F` bounds the declaration, not the wire width.
- Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/js2/js2.go` (a shared file, outside PATHS) never calls a slot hook, so this card cannot make `schema generate --lang js2` emit this slot's construct. Do not try, and do not edit `js2.go`. The runtime file is what this card delivers.

## THE TASK

- `internal/codegen/js2/runtime/slot_p05-int128-fixed.mjs`: an ES module exporting the trial function below. Two consumers load it differently, and it must work for both: the referee imports this one file by itself, so it must not import anything; and `RuntimeSource()` (`runtime.go`) appends every `runtime/slot_*.mjs` verbatim to `runtime.mjs`, so its top-level names must not collide with `runtime.mjs`'s or with another slot's: prefix every top-level name with `p05`. Keep the existing `js2SlotP05Int128Fixed` export or replace it, but do not leave it claiming `implemented: false`.
- `internal/codegen/js2/slot_p05-int128-fixed.go` declares the slot's pre-wired hook marker. It is not a function and nothing calls it with a unit; keep the identifier and its type unchanged (you may leave the file as it is).
- `compiler/carries_js2_p05-int128-fixed.go`: leave it without a registration. Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/js2/slot_p05-int128-fixed_test.go`: replace both failing stubs. Use `js2run(t, files, "main.mjs", args...)` from `foundation_test.go`; it writes `RuntimeSource()` as `runtime.mjs`, so `main.mjs` imports this slot's exports from `"./runtime.mjs"`, and it returns node's combined output. Read fixtures with `fixtureHex`/`fixtureBits` where the card names them and pass them to `main.mjs` as arguments; assert the output in Go. Print every verdict, refusals included, on stdout with exit 0, and keep `main.mjs`'s stderr quiet.

The two tests are `TestSlot_Js2_P05Int128Fixed` and `TestSlot_Js2_P05Int128FixedNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Read every corpus file from the repository at test time; never hard-code fixture bytes in the runtime or the test.

- `third_party/serialize.py/conformance/int128.txt`, `uint128.txt` and `fixed.txt` (`docs/PACKET-WIRE-ALGORITHM.md` §6 row 4). Records are separated by blank lines; `#` lines are comments; each record has `operation` (`int128`, `uint128` or `fixed`), `name`, `param` lines (for `fixed`: `integer_bits`, `fraction_bits`, `min`, `max`), `bytes` (space-separated uppercase hex pairs, possibly empty), then `expect value = <integer>` (decimal, or `0x` hex with an optional leading minus) with `consumed <bits>` and possibly a `writer canonical` line, or `expect refused <reason>`. Run every record as one field at bit zero in a whole packet: an accepted record must decode to exactly that value and bit count and re-encode to the same bytes; a refused record must refuse with the record's own token (`value_out_of_range`, `past_end`).
- The `fixed` records' `min`/`max` are whole-unit bounds: `fixed(I,F)` with `min = -100, max = 100` has raw bounds `-100 * 2^F`/`100 * 2^F`.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Js2_P05Int128Fixed` must also prove these refusals through the same codec:

- a read offset one above the span refuses as `value_out_of_range` (the `fixed.txt` record `fixed-q8-8-refuse-offset-one-past-the-raw-span` is one);
- a write outside its domain refuses as `invalid_value`: an `int128` value below `MIN` or above `MAX`, a `uint128` value of `2^128` or `-1`, a scaled fixed raw outside its raw bounds;
- a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`.

`TestSlot_Js2_P05Int128FixedNegativeControl`: take an accepted `fixed` record's packet in memory, add one to its offset (the first byte, for the Q8.8 worked example giving offset one past a value the reader accepts — use a record whose offset is below the span), and require the read to refuse or land on a different value than the unmodified packet, while the unmodified packet read the same way gives the record's value. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `value_out_of_range` (a read offset above its span), `invalid_value` (a write-side value outside its domain), `past_end`, `trailing_data` and `nonzero_padding` (in stream order: the field read first, so `past_end` and then `value_out_of_range` win over the end checks; then §3 `END`, which refuses a whole byte left after the field as `trailing_data` before it checks the final byte's unused bits for `nonzero_padding`).

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee runs `node driver.mjs <path to slot_p05-int128-fixed.mjs> ...` (Node v26), one request per process. The tokens arrive as argv and as a matching line on stdin. The module exposes one function:

- `export function p05Run(tokens)` returns the reply text without its newline. Each request describes one field at bit zero and one complete packet. Numeric tokens are canonical base-10 integers; byte tokens are lowercase hex, or a single hyphen for empty input or output. Layouts:
  - `encode uint128 VALUE` / `decode uint128 HEX`
  - `encode int128 MIN MAX VALUE` / `decode int128 MIN MAX HEX`
  - `encode fixed I F MIN MAX RAW` / `decode fixed I F MIN MAX HEX`
  - `encode ufixed I F MIN MAX RAW` / `decode ufixed I F MIN MAX HEX`
- `encode` returns `ok BITS HEX`; `decode` returns `ok BITS INTEGER`. BITS counts field bits before terminal byte padding. A refusal returns `refuse <token>` with the tokens above.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the 128-bit and fixed-point codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
