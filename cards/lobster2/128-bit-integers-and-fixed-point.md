---
language: lobster2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
revision: 4
canary: sprint-cards-a1994ead-554a-403a-a26c-a9cfe05d365d
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 86c95d4f972e57c3c7522f56140c59cef243132ec8e68266784c439a2b68f1a5
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_p05-int128-fixed.go, internal/codegen/lobster2/runtime/slot_p05-int128-fixed.lobster, internal/codegen/lobster2/slot_p05-int128-fixed_test.go, compiler/carries_lobster2_p05-int128-fixed.go
NEEDS: none
TEST: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `p05-int128-fixed` (surface `packet`): `uint128`, ranged `int128`, `fixed(I,F)` and `ufixed(I,F)` fields on the packet wire. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_p05-int128-fixed.go` registers `slotP05Int128Fixed` with `registerSlot`; the hook returns `slotUnimplemented("p05-int128-fixed")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) refuses in `scalarWire` every field that is not a `bool` or a bare 8/16/32/64-bit integer, so this card does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_p05-int128-fixed.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own bit packing and its own wide-integer arithmetic. Prefix every top-level name in it with `p05_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()` (packet end: false on a trailing byte or nonzero padding); `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_p05-int128-fixed.go` stays as it is: no carry key in `compiler/carries.go` names a packet construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is `docs/SPEC.md` §4.3 (the `uint128`, `int128`, `fixed(I,F)` and `ufixed(I,F)` rows), §4.6 (the equal-bound rule) and `docs/PACKET-WIRE-ALGORITHM.md` §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.1 (`bits_required`), §2.4 (`WRITE_SCALAR`) and §3 (`END`). Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed (`>>` is arithmetic): mask every unsigned shift, and compare unsigned values explicitly. Lobster has no 128-bit integer: carry wide values as 32-bit limbs (the port's four-group 128-bit path) or an equivalent wide representation, and never let a value pass through a single signed `int` where it can overflow. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

- A bare `uint128` is exactly 128 raw bits, little-endian: the value itself, no offset.
- A ranged `int128 | min = MIN, max = MAX` rides as the unsigned offset `value - MIN` in `bits_required(0, MAX - MIN)` bits: `bits_required` is the smallest bit count holding the span, and 0 bits when `MIN == MAX`. A read whose offset is above the span refuses; it never clamps.
- A `fixed(I,F)` or `ufixed(I,F)` field takes a raw scaled integer (the whole-unit value times `2^F`). With whole-unit bounds `MIN`/`MAX` the raw bounds are `MIN * 2^F` and `MAX * 2^F`, and the wire is the unsigned offset `raw - MIN * 2^F` in `bits_required(0, (MAX - MIN) * 2^F)` bits — the same ranged-offset encoding, at the scaled bounds. The declared storage width `I + F` bounds the declaration, not the wire width.
- Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero.

THE TASK.
- Runtime: implement the codec in `internal/codegen/lobster2/runtime/slot_p05-int128-fixed.lobster` (self-contained, `p05_` prefix on every top-level name), exposing the eight functions of the trial contract below. The wide values cross the call surface as canonical decimal strings, because no Lobster `int` holds them; inside, carry them in a wide representation of your choice.
- Tests, in `internal/codegen/lobster2/slot_p05-int128-fixed_test.go`:
  - `TestSlot_Lobster2_P05Int128Fixed`: with `lobster2run`, pass the slot file (read from `runtime/slot_p05-int128-fixed.lobster`) and a `main.lobster` that imports `"slot_p05-int128-fixed.lobster"`. Read every corpus file from the repository at test time; never hard-code fixture bytes in the runtime or the test. Run every record of `third_party/serialize.py/conformance/int128.txt`, `uint128.txt` and `fixed.txt` as one field at bit zero in a whole packet: an accepted record must decode to exactly that value and bit count and re-encode to the same bytes; a refused record must refuse with the record's own token (`value_out_of_range`, `past_end`). The `fixed` records' `min`/`max` are whole-unit bounds. Also prove: a write outside its domain refuses as `invalid_value` (an `int128` value below `MIN` or above `MAX`, a scaled fixed raw outside its raw bounds), a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`. The worked example: `fixed` with `I = 8, F = 8, min = -100, max = 100` and raw value `-832` encodes to `ok 16 c060` and decodes back to `-832`. Print every verdict, refusals included, and assert the markers on the Go side.
  - `TestSlot_Lobster2_P05Int128FixedNegativeControl`: take an accepted `fixed` record's packet in memory, add one to its offset (the first byte, for the Q8.8 worked example giving offset one past a value the reader accepts — use a record whose offset is below the span), and require the read to refuse or land on a different value than the unmodified packet, while the unmodified packet read the same way gives the record's value. Never modify a checked-in fixture.
- Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_p05-int128-fixed.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_p05-int128-fixed.lobster"` and calls the functions below, under `lobster-v2026.8`. Define exactly:
  - `def p05_encode_uint128(value: string) -> int, string, int:`
  - `def p05_decode_uint128(raw: string) -> int, string, int:`
  - `def p05_encode_int128(min: string, max: string, value: string) -> int, string, int:`
  - `def p05_decode_int128(min: string, max: string, raw: string) -> int, string, int:`
  - `def p05_encode_fixed(integer_bits: int, fraction_bits: int, min: string, max: string, raw_value: string) -> int, string, int:`
  - `def p05_decode_fixed(integer_bits: int, fraction_bits: int, min: string, max: string, raw: string) -> int, string, int:`
  - `def p05_encode_ufixed(integer_bits: int, fraction_bits: int, min: string, max: string, raw_value: string) -> int, string, int:`
  - `def p05_decode_ufixed(integer_bits: int, fraction_bits: int, min: string, max: string, raw: string) -> int, string, int:`
- The first returned `int` is `status`: `0` is ok, and every other code is one refusal, named by its spec token. On a refusal the other results are ignored but keep their declared types (for example `return 1, "", 0`). Each ok result is `(0, bytes_or_value, bits)`: the packet bytes on encode, the canonical decimal value on decode, and the field's logical bit count before terminal padding.

  | status | token | meaning |
  |---|---|---|
  | 1 | `past_end` | a packet shorter than the field |
  | 2 | `nonzero_padding` | a set unused bit in the final byte |
  | 3 | `trailing_data` | a whole byte left after the field |
  | 4 | `value_out_of_range` | a read offset above its span |
  | 5 | `invalid_value` | a write-side value outside its domain |

- Refusal order follows the stream: the field read comes first, so `past_end` and then `value_out_of_range` win over the end checks; then `docs/PACKET-WIRE-ALGORITHM.md` §3 `END` refuses a whole byte left after the field as `trailing_data` before it checks the final byte's unused bits for `nonzero_padding`.
- A write outside its domain refuses as `invalid_value`: an `int128` value below `MIN` or above `MAX`, a `uint128` value below zero or above `2^128 - 1`, a scaled fixed raw outside its raw bounds. `p05_encode_uint128` is handed `value` as the canonical base-10 token itself, a string of any length, so `-1` and `340282366920938463463374607431768211456` (`2^128`, a 129-bit value) both reach it and both return status `5`; neither wraps, clamps nor truncates.
- The referee's driver passes the request as a token line (tokens as argv after `--` and as a matching line on stdin): `encode uint128 VALUE` / `decode uint128 HEX`; `encode int128 MIN MAX VALUE` / `decode int128 MIN MAX HEX`; `encode fixed I F MIN MAX RAW` / `decode fixed I F MIN MAX HEX`; `encode ufixed I F MIN MAX RAW` / `decode ufixed I F MIN MAX HEX`. `encode` returns `ok BITS HEX`; `decode` returns `ok BITS INTEGER`; a refusal returns `refuse <token>`. Numeric tokens are canonical base-10 integers; byte tokens are lowercase hex, or a single hyphen for empty input or output. The `integer_bits` argument bounds the declaration only and does not change the wire.

PUBLIC TEXT. Technical description only: the 128-bit and fixed-point codec, its refusals and the tests that prove it. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS and state that `DONE-WHEN` is green: the slot's corpus accepted exactly, its refusals refused by name, and its negative control went red where the digest says. No other file changed.
