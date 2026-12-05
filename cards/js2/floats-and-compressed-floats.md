---
language: js2
feature: floats and compressed floats
slot: p04-floats-compressed
base: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
schema: https://github.com/mas-bandwidth/schema
revision: 5
cases_sha256: 188aecf9d87735f4e33852bef0707005bfaa37b14b99275166503b84ebbd999b
canary: sprint-cards-63c65a37-da41-4cf4-a25d-604db7734912
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
PATHS: internal/codegen/js2/slot_p04-floats-compressed.go, internal/codegen/js2/runtime/slot_p04-floats-compressed.mjs, internal/codegen/js2/slot_p04-floats-compressed_test.go, compiler/carries_js2_p04-floats-compressed.go
NEEDS: none
TEST: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/js2/
DONE-WHEN: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/js2/
TAGS: lang=js2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=3096874ffc05f4fdf71ba0d43c465a8165e17b71

# js2-p04-floats-compressed

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `js2` target is a Go generator under `internal/codegen/js2` (behind the build tag `schema_leg_js2`) with pre-wired slot stubs. This card fills the `p04-floats-compressed` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 and `docs/PACKET-WIRE-ALGORITHM.md` §1.1, §1.4, §2.1 (`bits_required`), §2.4 (the `float32`/`float64` rows), §2.5 (compressed float, write), §3.3 (the `float32`/`float64` rows), §3.4 (compressed float, read), §3 (`END`); the oracle rules are §6.

- `float32` is the 32-bit IEEE-754 pattern as one 32-bit group; `float64` is the 64-bit pattern, low 32 bits first, so on a whole packet the bytes are the pattern in little-endian order. Every finite pattern is kept bit for bit: `-0` and the subnormals are never flushed, canonicalized or re-signed. A pattern whose exponent field is all ones (any NaN, either infinity) is refused as `non_finite_float` (`float.txt:122`; also `docs/PACKET-WIRE-ALGORITHM.md` §2.4), on read (test the raw bits) and on write.
- A compressed `float32 | min, max, resolution` is folded with float32 arithmetic, every step rounding to float32 (in JS, `Math.fround` each operand and each result): `delta = f32(max) - f32(min)`, `values = delta / f32(resolution)`, clamp `values` to `[1, 4294967040]` (a `values` below 1 becomes 1; one above 4294967040 becomes 4294967040), `steps = ceil(values)`, `wire_bits = bits_required(0, steps)` (the bit length of `steps`). The quantized step index `integer` is written in `wire_bits` bits (`PUT_BITS`, LSB-first). `docs/SPEC.md` §4.6 and `docs/PACKET-WIRE-ALGORITHM.md` §2.5 say a triple that needs that clamp does not compile, but the corpus exercises clamped declarations at runtime (`compressed_float.txt`, the clamp-band records from line 195): this standalone runtime takes the triple as given and applies the clamp as a runtime fold, as the corpus pins; the compile-time refusal is the compiler's, not this card's. The trial only passes finite triples with `max > min` and `resolution > 0`. A read refuses `integer > steps` as `value_out_of_range` (`compressed_float.txt:110`); reject, never clamp. §2.5's quantizer clamps its own rounded integer to `steps`, but the trial encode takes a step index directly, so a step above `steps` is not a quantizer output and the contract refuses it, also as `value_out_of_range` (this card's contract name for both directions; SPEC §5.1 row 10's recommended `out_of_range`/`invalid_value` are not what the referee accepts). The encode API takes a step index directly. Quantization from an input float is outside its scope. On decode, apply §3.4’s binary32 dequantization to test finiteness. Return the accepted step index and wire bit count. The API has no floating-point return value.
- The referee scores the conformance corpus's refusal tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` §3 (`END`, `GET_BITS`) says only `REFUSE` and names none: `past_end` (a read past the packet end, `bits.txt:154`), `trailing_data` (a whole byte left after the object, `end.txt:11`) and `nonzero_padding` (a set unused bit in the final byte, `end.txt:14`, or nonzero alignment padding, `string.txt:137`).
- JavaScript's `<<`, `|` and `&` work on signed 32-bit integers: `0xff << 24` is negative. Build a 32-bit pattern with `>>> 0` or with multiplication (`b3 * 2 ** 24 + ...`), and take its top byte with `>>> 24`.
- A whole packet ends per §3 (`END`): the final byte's unused high bits must be zero and no whole byte may follow the last field. A one-field packet is exactly `ceil(bits / 8)` bytes.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/js2/js2.go` (a shared file, outside PATHS) emits only `bool` and bare unsigned `uint8`..`uint64` packet fields; `classifyField` refuses every float field, so this card cannot make `schema generate --lang js2` emit a float. Do not try, and do not edit `js2.go`. The runtime module is what this card delivers.

## THE TASK

- `internal/codegen/js2/runtime/slot_p04-floats-compressed.mjs`: an ES module exporting the trial functions below. Two consumers load it differently, and it must work for both: the referee imports this one file by itself (no `runtime.mjs` beside it), so it must not import anything (write your own bit cursor in this file); and `RuntimeSource()` (`runtime.go`) appends every `runtime/slot_*.mjs` verbatim to `runtime.mjs`, so its top-level names must not collide with `runtime.mjs`'s (`Refused`, `InvalidValue`, `BitWriter`, `BitReader`, `LEB128_MAX_BYTES`, `FNV_OFFSET`, `FNV_PRIME`, `ID_TABLE_MAX`, the exported helpers such as `isFiniteF32`/`isFiniteF64`) or with another slot's: prefix every top-level name with `p04` (another slot may export `encode`/`decode`). Keep the existing `js2SlotP04FloatsCompressed` export or replace it, but do not leave it claiming `implemented: false`. For the two-field `CompressedProbe` packet, read or write each field at a bit cursor the module keeps itself (the second field starts at bit 10, not on a byte boundary), and export the two probe functions of the trial contract below, built on that cursor; the test shows both steps, the 24-bit count, the packet end and the refusal through them.
- `internal/codegen/js2/slot_p04-floats-compressed.go` declares `var slotP04FloatsCompressed = slotHook("p04-floats-compressed")`, a named marker that `slots.go`'s `slots` list references. It is not a function and nothing calls it with a unit; keep the identifier and its type unchanged (you may leave the file as it is).
- `compiler/carries_js2_p04-floats-compressed.go`: leave it without a registration. No carry key names a packet float (the keys are the `carry*` constants in `compiler/carries.go`), and registering one would claim a construct this card does not carry.
- `internal/codegen/js2/slot_p04-floats-compressed_test.go`: replace both failing stubs. Use `js2run(t, files, "main.mjs", args...)` from `foundation_test.go`; it writes `RuntimeSource()` as `runtime.mjs`, so `main.mjs` imports this slot's exports from `"./runtime.mjs"`, and it returns node's combined output. Read fixtures with `fixtureHex`/`fixtureBits` (paths relative to the repository root, e.g. `testdata/wire/compressed_probe.bin`) and pass them to `main.mjs` as arguments; assert the output in Go. `fixtureHex` only reads repository paths: read a `t.TempDir()` copy with `os.ReadFile` and `hex.EncodeToString`. `js2run` calls `t.Fatalf` when node exits nonzero and returns stdout and stderr merged: print every verdict, refusals included, on stdout with exit 0, and keep `main.mjs`'s stderr quiet. How `main.mjs` receives its inputs and prints its results is yours to choose (a `BigInt` prints with `toString()`; `JSON.stringify` rejects it).

The two tests are `TestSlot_Js2_P04FloatsCompressed` and `TestSlot_Js2_P04FloatsCompressedNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `testdata/wire/compressed_probe.bin` (3 bytes; `testdata/wire/compressed_probe.bits` holds `24`) is the golden of the `CompressedProbe` type in `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (`steps` 1000, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (`steps` 10000, 14 bits). Reading it field by field (LSB-first, declaration order) must give step 1 for `boundary` and step 142 for `offset`, consume 24 bits and pass the packet end; writing steps 1 and 142 must reproduce the 3 bytes. Assert both steps, the bit count and the bytes; read the `.bin` and `.bits` files at test time and do not hard-code them in the implementation.

Single-field worked examples (`bytes` is the whole packet, lowercase hex; a float `pattern` is the IEEE-754 bit pattern in big-endian hex):

| layout | pattern | bytes |
|---|---|---|
| float32 | `3f800000` (1.0) | `0000803f` |
| float32 | `80000001` (negative subnormal) | `01000080` |
| float64 | `3ff0000000000000` (1.0) | `000000000000f03f` |
| float64 | `8000000000000000` (-0.0) | `0000000000000080` |
| float64 | `0000000000000001` (subnormal) | `0100000000000000` |

| min | max | resolution | steps | bits | step | bytes |
|---|---|---|---|---|---|---|
| 0 | 10 | 0.01 | 1000 | 10 | 1000 | `e803` |
| -5 | 5 | 0.001 | 10000 | 14 | 10000 | `1027` |
| 0 | 1 | 0.01 | 100 | 7 | 100 | `64` |
| 0 | 0.3 | 0.1 | 3 | 2 | 3 | `03` |
| 0 | 16777215 | 1 | 16777215 | 24 | 0 | `000000` |

The `[0, 0.3]` row is the float32 fold at work: `f32(0.3) / f32(0.1)` is 3.0000000745 in double, which a fold that skips the final `Math.fround` would ceil to 4 (3 bits).

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Js2_P04FloatsCompressed` must also prove these refusals through the same codec:
- `non_finite_float`: float32 pattern `7f800000` (+Inf) on encode and its bytes `0000807f` on decode; float32 `ff800001` (a NaN) on decode (bytes `010080ff`); float64 `7ff8000000000000` (NaN) on encode and its bytes `000000000000f87f` on decode;
- `value_out_of_range`: step 1001 for `[0, 10]` at 0.01 on encode; packet `e903` (step 1001) for `[0, 10]` at 0.01 on decode; packet `7f` (127) for `[0, 1]` at 0.01 on decode;
- `past_end`: a float32 packet of 3 bytes; `nonzero_padding`: the compressed packet `e807` for `[0, 10]` at 0.01 (step 1000, but bit 10, an unused high bit of the final byte, is set); `trailing_data`: `e80300` for `[0, 10]` at 0.01 (a valid step-1000 packet plus one `00` byte) and a float32 packet `0000803f00`.

`TestSlot_Js2_P04FloatsCompressedNegativeControl`: copy `compressed_probe.bin` into `t.TempDir()`, overwrite `boundary`'s 10 bits with step 1001 (byte 0 becomes `e9`, and the two low bits of byte 1 become `11`, so byte 1 goes from `38` to `3b`), and require the read of that copy to refuse at `boundary` with `value_out_of_range`, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## TRIAL DRIVER CONTRACT (PUBLIC NODE ESM CALL SURFACE)
The external referee compares both the hexadecimal bytes and the bit count returned by each successful encode. Under Node v26 the referee calls these eight exports in the standalone slot and in the assembled module produced by the submitted repository’s `RuntimeSource()`:
- `export function p04DecodeFloat32(bytes)` (`bytes` a `Uint8Array`, the whole packet) — returns `["ok", pattern]` with `pattern` the raw 32-bit IEEE-754 pattern as an unsigned integer `Number` in `[0, 2^32 - 1]`; `["non_finite_float"]` for an all-ones exponent; `["past_end"]` if `bytes.length < 4`; `["trailing_data"]` if `bytes.length > 4` and the pattern in the first 4 bytes is finite (the order is below).
- `export function p04EncodeFloat32(pattern)` (`pattern` a `Number` in `[0, 2^32 - 1]`) — returns `["ok", lowercaseHexString, 32]`, or `["non_finite_float"]`.
- `export function p04DecodeFloat64(bytes)` — returns `["ok", pattern]` with `pattern` a `BigInt` in `[0, 2^64 - 1]`; `["non_finite_float"]`; `["past_end"]` if `bytes.length < 8`; `["trailing_data"]` if `bytes.length > 8` and the pattern in the first 8 bytes is finite.
- `export function p04EncodeFloat64(pattern)` (`pattern` a `BigInt`) — returns `["ok", lowercaseHexString, 64]`, or `["non_finite_float"]`.
- `export function p04DecodeCompressed(min, max, resolution, bytes)` (`min`, `max`, `resolution` `Number`s parsed from the declaration's decimal text, e.g. `0.1`; `bytes` a `Uint8Array`) — returns `["ok", stepNumber, bitsNumber]` (`bitsNumber` is `wire_bits`); `["value_out_of_range"]` if the step read is above `steps`; `["non_finite_float"]` if the step's decoded value is not finite (the last section below); `["past_end"]`, `["trailing_data"]` or `["nonzero_padding"]` for the wire damage above.
- `export function p04EncodeCompressed(min, max, resolution, step)` (`step` a non-negative integer `Number`) — returns `["ok", lowercaseHexString, bitsNumber]`, or `["value_out_of_range"]` if `step > steps`.
- `export function p04DecodeCompressedProbe(bytes)` (`bytes` a `Uint8Array`, a whole `CompressedProbe` packet: `boundary` then `offset`, declared as in PUBLIC VECTORS) — returns `["ok", boundaryStep, offsetStep, bitsNumber]` (`bitsNumber` is the bits the two fields consume, 24); `["value_out_of_range"]` if either step is above its field's `steps`; `["past_end"]`, `["trailing_data"]` or `["nonzero_padding"]` for the wire damage above.
- `export function p04EncodeCompressedProbe(boundaryStep, offsetStep)` (non-negative integer `Number`s) — returns `["ok", lowercaseHexString, bitsNumber]`, or `["value_out_of_range"]` if either step is above its field's `steps`.
A decode checks in stream order, field by field: too few bits left for the field is `past_end`; then the field's own check (a non-finite pattern is `non_finite_float`; a step above `steps` is `value_out_of_range`, and after that a step whose decoded value is not finite is `non_finite_float`); then the end rule, `trailing_data` before `nonzero_padding`. So a 5-byte float32 packet holding a NaN is `non_finite_float`, a 5-byte packet holding `3f800000` is `trailing_data`, and for `[0, 10]` at 0.01 the packets `e90300` and `e907` (step 1001 with a trailing byte, or with a set padding bit) are both `value_out_of_range`; a two-byte `CompressedProbe` packet whose `boundary` is step 1001 is `value_out_of_range` (the field check comes before `offset` runs past the end). Every count is a JS integer `Number`. Never throw: an exception or any other return shape is a failed case.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`p04DecodeCompressed` also refuses with `non_finite_float` (it returns `["non_finite_float"]`) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:437`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour (`bytes FD FF FF`, step 16777213 in 24 bits). The declaration of both records is `min = 30423614405477505635920876929024`, `max = 340282346638528859811704183484516925440`, `resolution = 20282409603651670423947251286016` (`steps` 16777214). The test must cover both records.

## PUBLIC TEXT

Describe the technical change only: the float and compressed-float codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
