---
language: java2
feature: floats and compressed floats
slot: p04-floats-compressed
base: 70fdd43492804abd52db2d1023b802ead400d023
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-148018ed-350a-4452-bb83-c386a9b5d705
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 36d84620e33fef8699e614784bee0d6c62e491054e005ddc900739ee06079007
---
tier: pro
BASE: 70fdd43492804abd52db2d1023b802ead400d023
PATHS: internal/codegen/java2/slot_p04-floats-compressed.go, internal/codegen/java2/runtime/slot_p04-floats-compressed.java, internal/codegen/java2/slot_p04-floats-compressed_test.go, compiler/carries_java2_p04-floats-compressed.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/java2/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/java2/
TAGS: lang=java2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=70fdd43492804abd52db2d1023b802ead400d023

# java2-p04-floats-compressed

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `java2` target is a Go generator under `internal/codegen/java2` (behind the build tag `schema_leg_java2`) with pre-wired slot stubs. This card fills the `p04-floats-compressed` slot and edits only the files in PATHS; touch no shared file.

At BASE the four PATHS files are stubs: `runtime/slot_p04-floats-compressed.java` is only `package schema;` and a comment; `slot_p04-floats-compressed.go` registers a hook that returns `UnimplementedSlot("p04-floats-compressed")`; `slot_p04-floats-compressed_test.go` holds two tests that call `t.Fatalf("unimplemented: java2-p04-floats-compressed")`; `compiler/carries_java2_p04-floats-compressed.go` is an empty `package compiler` file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `float32`, `float64` and compressed `float32` rows) and `docs/PACKET-WIRE-ALGORITHM.md` §2.4, §2.5 (compressed float write), §3.3, §3.4 (compressed float read) and §3 (`END`); the oracle rules are §6.

- `float32` rides as the 32-bit IEEE-754 bit pattern, `float64` as the 64-bit pattern (low 32 bits first, so the packet is the 8 little-endian bytes of the pattern). `-0` and subnormals are bit-exact. A pattern whose exponent field is all ones (NaN with any payload or sign, either infinity) is non-finite: a read refuses it as `non_finite_float` before the value is produced, and a write refuses it too.
- Compressed `float32 | min, max, resolution`, in float32 arithmetic (Java `float`; Java 17+ float arithmetic is strict IEEE-754, and never use `Math.fma`): `delta = max - min`; `values = delta / res` clamped to `[1, 4294967040]`; `steps = ceil(values)`; `wire_bits = bits_required(0, steps)` (the bit length of `steps`). Examples: `[0, 10]` at `0.01` is 1000 steps in 10 bits; `[-5, 5]` at `0.001` is 10000 steps in 14 bits.
- Compressed write: refuse a value that is NaN, infinite or outside `[min, max]` before quantizing; `normalized = (value - min) / delta`; `scaled = normalized * steps` rounded to float32; `integer = floor(scaled + 0.5)`; if `integer > steps` then `integer = steps` (the quantization clamp, not a value clamp); write `integer` in `wire_bits` bits.
- Compressed read: `integer = GET_BITS(wire_bits)`; refuse `integer > steps` (never clamp); `value = (integer / (float) steps) * delta` rounded to float32, then `+ min` (two roundings). A decoded value that is not finite refuses as `non_finite_float`. The decode is bounded by `[min, min + delta]`, not by `[min, max]`: a finite decode above `max` is accepted as is.
- A whole packet ends per §3 `END`: the final byte's unused high bits must be zero and no whole byte may follow the last field; exhaustion mid-field refuses.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/java2/java2.go` (a shared file, outside PATHS) emits only one marker class per schema file (package, `PROTOCOL_ID`) and never calls a slot hook, so this card cannot make `schema generate --lang java2` emit a float field. Do not try, and do not edit `java2.go`. The generated `Write<Name>`/`Read<Name>` API that `docs/PORT-JAVA2.md` describes is not part of this card; the runtime file is what this card delivers. `testdata/wire/bench_packet.bin` spans several packet slots and is outside this card.

## THE TASK

- `internal/codegen/java2/runtime/slot_p04-floats-compressed.java`: `package schema;` with a package-private `final class P04` holding the trial methods of the contract below plus two value-level methods the tests use:
  - `static int quantize(float min, float max, float res, float value, long[] step)` — the compressed write's quantization of a value: return `3` (`non_finite_float`) for a NaN or an infinity and `2` (`value_out_of_range`) for a finite value outside `[min, max]`, else set `step[0]` to the integer and return `0`;
  - `static int dequantize(float min, float max, float res, long step, float[] value)` — the compressed read's value: return `2` (`value_out_of_range`) if `step > steps`, `3` (`non_finite_float`) if the decoded value is not finite, else set `value[0]` and return `0`.
  The referee compiles the file with only its own `Driver.java` (`javac --release 21 -encoding UTF-8 -d classes Driver.java slot_p04-floats-compressed.java`), without the foundation runtime, so the file must use `java.*` only and must not reference `schema.BitReader`, `schema.BitWriter`, `Refused` or any other runtime class. Keep every class in it non-`public` (the file name is not a class name). `Float.intBitsToFloat`/`Float.floatToRawIntBits` (and the `Double` pair) move between patterns and values; use the raw variants so NaN payloads are not canonicalized. For the two-field `CompressedProbe` packet, add package-private static helpers that read or write one field at a bit cursor the file keeps itself (for example over a `byte[]` and an `int[]` bit position).
- `internal/codegen/java2/slot_p04-floats-compressed.go` registers `registerSlot("p04-floats-compressed", func() error {...})`. Nothing calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_java2_p04-floats-compressed.go`: leave it without a registration. No carry key names a packet float (the keys are the `carry*` constants in `compiler/carries.go`, all table-wire rules), and registering one would claim a construct this card does not carry.
- `internal/codegen/java2/slot_p04-floats-compressed_test.go`: replace both failing stubs. `java2run` (in `foundation_test.go`) compiles only the runtime and a default-package `Main`, which cannot reach the package-private `schema.P04`, so add a small helper in this test file following `java2run`'s pattern: in `t.TempDir()`, write the slot file (read from `runtime/slot_p04-floats-compressed.java` in the package directory) and a test main in `package schema` (for example `schema/SlotMain.java`), compile with `javac --release 21 -encoding UTF-8 -d classes ...`, run `java -cp classes schema.SlotMain`, and assert its output in Go. Pass fixture paths or bytes as arguments or files; `fixtureBytes(t, "wire", "compressed_probe.bin")`/`fixtureBits(t, "wire", "compressed_probe.bits")` read `testdata/`. The conformance corpus is outside `testdata/`: from the package directory it is `../../../third_party/serialize.py/conformance/<name>.txt`. Keep the build and run under a timeout as `java2run` does; compile once per test and run every vector through one JVM.

The two tests are `TestSlot_Java2_P04FloatsCompressed` and `TestSlot_Java2_P04FloatsCompressedNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `testdata/wire/compressed_probe.bin` (3 bytes `01 38 02`; `testdata/wire/compressed_probe.bits` holds `24`) is the `CompressedProbe` type of `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (1000 steps, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (10000 steps, 14 bits), LSB-first. Decoding gives boundary integer 1 (value bits `0x3C23D70B`) and offset integer 142 (value bits `0xC09B74BC`); `quantize` of each decoded value gives back 1 and 142, and writing those integers reproduces the 3 bytes and 24 bits.
- The classic conformance corpora in `third_party/serialize.py/conformance/`. Format: records separated by blank lines, `#` lines are comments; each record has `operation <op>`, `name <name>`, optional `param <key> = <value>` lines, `bytes <hex pairs>` (uppercase pairs separated by spaces; the line may be just `bytes` for an empty stream), then `expect bits = 0x<hex>` (an accepted read and the IEEE-754 pattern of its value) or `expect refused <reason>`, and for accepted reads `consumed <bits>`. Each corpus reason is a token of REFUSAL CODES below (`past_end` `1`, `value_out_of_range` `2`, `non_finite_float` `3`).
  - `float.txt`: every `operation float` record (skip its two `operation sequence` records) is a whole 4-byte `float32` packet. Each accepted record must decode to its `expect bits` and re-encode to the same bytes; each refusal must refuse with the code of its reason.
  - `double.txt`: every `operation double` record, the same way, as a whole 8-byte `float64` packet.
  - `compressed_float.txt`: every `operation compressed_float` record is a whole one-field packet with `param min`, `param max`, `param res` (parse each with `Float.parseFloat`). For an accepted record, `decodeCompressed` must succeed with `consumed` bits, `dequantize` of the decoded integer must give exactly the `expect bits` pattern, and `encodeCompressed` of that integer must reproduce the bytes. `expect refused value_out_of_range` must be refused by `decodeCompressed` with `2`, `expect refused past_end` with `1`, and the one `expect refused non_finite_float` record (its integer decodes to infinity) is accepted by `decodeCompressed` and refused by `dequantize` with `3`. A record with a `writer_input bits = 0x<hex>` line also requires `quantize` of that value to give the integer in its bytes.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Java2_P04FloatsCompressed` must also prove these refusals through the same codec:
- NaN bits: the `float32` pattern `0x7FC00000` refuses as `non_finite_float` on read (packet `00 00 c0 7f`) and on write;
- `+Inf` bits: the `float32` pattern `0x7F800000` refuses as `non_finite_float` on read and on write;
- a compressed integer of steps + 1: integer 1001 for `[0, 10]` at `0.01` refuses as `value_out_of_range` on read and on `encodeCompressed`;
- an off-range finite write: `quantize` of `10.5` for `[0, 10]` at `0.01`, and of `-5.5` for `[-5, 5]` at `0.001`, returns `2` (`value_out_of_range`); `quantize` of NaN returns `3`.

`TestSlot_Java2_P04FloatsCompressedNegativeControl`: copy `compressed_probe.bin` into `t.TempDir()`, set its low 10 bits (the `boundary` integer) to 1001, one above its 1000 steps (the copy becomes `e9 3b 02`), and require the `CompressedProbe` read of that copy to refuse at `boundary`, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL CODES

Every trial method returns an `int`: `0` is success, and every other code is exactly one refusal token that BASE itself defines. The read and the write both report an off-range value, length or step as `value_out_of_range` (the corpus's read-side name; `docs/SPEC.md` §5.1 row 10 recommends `invalid_value` for the write side, and this surface reports that case with the same code `2`).

| code | token | where BASE defines it |
|---|---|---|
| `1` | `past_end` | a read past the packet end: `docs/PACKET-WIRE-ALGORITHM.md` §1.1 `GET_BITS` exhaustion; `expect refused past_end` in `third_party/serialize.py/conformance/bits.txt`, `float.txt`, `string.txt` |
| `2` | `value_out_of_range` | a value, length or step off its declared range: `expect refused value_out_of_range` in `third_party/serialize.py/conformance/int.txt`, `compressed_float.txt`, `string.txt` |
| `3` | `non_finite_float` | a NaN or an infinity: `docs/SPEC.md` §4.3 float rows, `docs/PACKET-WIRE-ALGORITHM.md` §2.4/§3.3; `float.txt`, `double.txt` |
| `4` | `nonzero_padding` | nonzero align padding (`docs/PACKET-WIRE-ALGORITHM.md` §1.2 `ALIGN_READ`) or a nonzero unused bit in the final byte (§3 `END`); `third_party/serialize.py/conformance/align.txt`, `end.txt`, `string.txt` |
| `5` | `trailing_data` | a whole byte left after the object (§3 `END`); `third_party/serialize.py/conformance/end.txt` |
| `6` | `embedded_nul` | a `0x00` among a `string`'s used bytes (`docs/PACKET-WIRE-ALGORITHM.md` §3.6); `string.txt` |
| `7` | `invalid_utf8` | ill-formed UTF-8 in a `string` (`docs/PACKET-WIRE-ALGORITHM.md` §3.6); `string.txt` |

A slot returns only the codes its contract names. The referee prints the token of each code; any other code fails the case.

## TRIAL DRIVER CONTRACT (PUBLIC JVM CALL SURFACE)
The referee calls, on `schema.P04`. The referee's own `Driver.java` is `package schema;`, so it reaches the package-private class; declare the methods below `static` with no access modifier or `public`. It returns the codes of REFUSAL CODES: `1`, `2`, `3`, `4`, `5`. Each `decode*` reads one whole packet in stream order: fewer bits than the field needs is `1` (`past_end`); then the field's own check (`3` for a non-finite float, `2` for a compressed integer above `steps`); then `END`: a whole byte left over is `5` (`trailing_data`), a nonzero unused bit in the final byte is `4` (`nonzero_padding`). Each `encode*` gets an 8-byte zero-filled `out`, writes the packet into `out[0..nout[0]-1]` and sets the bit count.
- `static int decodeFloat32(byte[] in, int[] bits)` — `bits[0]` is the IEEE-754 pattern of the 4-byte little-endian packet.
- `static int encodeFloat32(int bits, byte[] out, int[] nout, int[] nbits)` — `3` if the pattern is non-finite; else 4 little-endian bytes, `nout[0] = 4`, `nbits[0] = 32`.
- `static int decodeFloat64(byte[] in, long[] bits)` and `static int encodeFloat64(long bits, byte[] out, int[] nout, int[] nbits)` — the same over 8 bytes and 64 bits.
- `static int decodeCompressed(float min, float max, float res, byte[] in, long[] step, int[] bits)` — `step[0]` is the integer read in `wire_bits` bits (`2` if it is above `steps`), `bits[0] = wire_bits`.
- `static int encodeCompressed(float min, float max, float res, long step, byte[] out, int[] nout, int[] bits)` — `2` if `step < 0` or `step > steps`; else write `step` in `wire_bits` bits LSB-first, `nout[0] = (wire_bits + 7) / 8`, `bits[0] = wire_bits`.
The referee parses the declaration's `min`, `max` and `resolution` decimal strings with `Float.parseFloat` and only sends declarations whose triple is finite in float32. Never throw and never clamp a read.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`decodeCompressed` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Describe the technical change only: the float and compressed-float codecs, their refusals and the tests that prove them. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
