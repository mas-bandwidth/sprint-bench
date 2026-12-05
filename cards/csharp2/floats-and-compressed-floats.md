---
language: csharp2
feature: floats and compressed floats
slot: p04-floats-compressed
base: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-34bd9031-2f91-4555-b3e8-50b3292912a1
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 36d84620e33fef8699e614784bee0d6c62e491054e005ddc900739ee06079007
---
tier: pro
BASE: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
PATHS: internal/codegen/csharp2/slot_p04-floats-compressed.go, internal/codegen/csharp2/runtime/slot_p04-floats-compressed.cs, internal/codegen/csharp2/slot_p04-floats-compressed_test.go, compiler/carries_csharp2_p04-floats-compressed.go
NEEDS: none
TEST: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/csharp2/
DONE-WHEN: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/csharp2/
TAGS: lang=csharp2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=96c68a4acdcec005f7b28826bc32ddd54cafb4eb

# csharp2-p04-floats-compressed

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `csharp2` target is a Go generator under `internal/codegen/csharp2` (behind the build tag `schema_leg_csharp2`) with pre-wired slot stubs. This card fills the `p04-floats-compressed` slot and edits only the files in PATHS; touch no shared file.

What each PATHS file is at BASE:

- `internal/codegen/csharp2/runtime/slot_p04-floats-compressed.cs`: a stub, `namespace Schema { public static class P04FloatsCompressed { } }`.
- `internal/codegen/csharp2/slot_p04-floats-compressed.go`: `registerSlot("p04-floats-compressed", ...)` whose hook returns `unimplemented("p04-floats-compressed")`.
- `internal/codegen/csharp2/slot_p04-floats-compressed_test.go`: `TestSlot_Csharp2_P04FloatsCompressed` and `TestSlot_Csharp2_P04FloatsCompressedNegativeControl`, both `t.Fatalf("unimplemented: csharp2-p04-floats-compressed")`.
- `compiler/carries_csharp2_p04-floats-compressed.go`: a package comment and no registration.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `float32`, `float64` and compressed `float32 | min, max, resolution` rows) and `docs/PACKET-WIRE-ALGORITHM.md` §2.4 (`WRITE_SCALAR`), §2.5 (compressed float write), §3.3, §3.4 (compressed float read) and §3 (`END`).

- `float32` is the 32-bit IEEE-754 pattern, `float64` the 64-bit pattern as two 32-bit groups low group first; on an aligned stream both are the little-endian bytes of the pattern. Every finite pattern is kept bit exact (negative zero and subnormals included). A pattern whose exponent field is all ones (NaN of any sign or payload, either infinity) is refused as `non_finite_float`, on write and on read.
- Compressed float constants, in float32 arithmetic: `delta = max - min`, `values = delta / resolution` clamped to `[1, 4294967040]`, `steps = ceil(values)`, `wire_bits = bits_required(0, steps)` (the bit length of `steps`). The wire is the step index `integer` in `wire_bits` bits.
- Read: an `integer > steps` refuses as `value_out_of_range` (never clamp). The value is `normalized = integer / (float)steps`, `scaled = normalized * delta` rounded to float32, then `scaled + min` rounded to float32: every step in float32, never widened to double, never fused. A decoded value that is not finite refuses as `non_finite_float`.
- Write (value to step): refuse a NaN or an infinity (`non_finite_float`) and a finite value outside `[min, max]` (`invalid_value`) before quantizing; a step index above `steps` handed to the step-level encode is also `invalid_value`; then `normalized = (value - min) / delta`, `scaled = normalized * steps` rounded to float32, `integer = floor(scaled + 0.5f)`, and `integer = steps` if it came out above `steps` (the quantization clamp of §2.5, not a value clamp).
- A whole packet ends per §3 (`END`): it is `CEIL8(bits)` bytes exactly (fewer is `past_end`, more is `trailing_data`) and the final byte's unused high bits must be zero (`nonzero_padding`). The tokens and their numeric codes are in REFUSAL CODES below.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/csharp2/csharp2.go` (a shared file, outside PATHS) never calls a slot hook, and its `checkScalar` refuses every field kind other than `bool` and bare 8/16/32/64-bit integers (a float field is `the field kind is not yet supported`); the hook returns only an `error`, so it could not hand back source anyway. This card therefore cannot make `schema generate --lang csharp2` emit a float field. Do not try, do not edit `csharp2.go`, and do not add a separate generator entry point. `docs/PORT-CSHARP2.md` describes the finished port (`WriteStream`/`ReadStream`, `Write<Name>`/`Read<Name>` returning `bool`); the foundation at this base ships `BitWriter`/`BitReader` and `Floats` in the emitted `Schema.cs` (`runtime.go`). None of them is part of this card's contract. `Generate` does emit every `runtime/*.cs` file (embedded by `runtime_slots.go`) beside `Schema.cs`, so the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/csharp2/runtime/slot_p04-floats-compressed.cs`: `namespace Schema`, `public static class P04FloatsCompressed` with the trial methods below. The referee compiles it with only its own `driver.cs` (a .NET 10 project with implicit usings disabled), without `Schema.cs`, so the file must use the `System` namespaces only (write its own `using` lines) and must not reference `BitWriter`, `BitReader`, `Floats`, `Refused` or any other foundation type. In the test build it is compiled together with `Schema.cs` and every other `runtime/slot_*.cs` stub in `namespace Schema`, so declare no other namespace-level type: put any helper inside `P04FloatsCompressed`. For the two-field `CompressedProbe` packet, add public static helpers that read or write one field at a bit cursor the class keeps itself (for example over a `byte[]` and a `ref int` bit position).
- `internal/codegen/csharp2/slot_p04-floats-compressed.go` registers `registerSlot("p04-floats-compressed", func(u *ir.Unit) error {...})`. `Generate` never calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_csharp2_p04-floats-compressed.go`: leave it without a registration. No carry key names a packet float (the keys are the `carry*` constants in `compiler/carries.go`), and registering one would claim a construct this card does not carry.
- `internal/codegen/csharp2/slot_p04-floats-compressed_test.go`: replace both failing stubs. Call `Generate` on a unit with no declarations (for example `&ir.Unit{Package: "trial"}`) to get `Schema.cs` and every runtime slot file, add a `Program.cs` that exercises `Schema.P04FloatsCompressed`, run it with `csharp2run(t, files)` from `foundation_test.go` (it builds and runs the program and fails the test if the program exits nonzero; it returns the program's combined output), and assert its output in Go. Read the fixtures in Go (`readFixture(t, "../../../testdata/wire/compressed_probe.bin")` and so on; the helper `hexBytes` formats bytes as a C# array initializer) and pass them in. Pass float parameters to C# as their bit patterns (`BitConverter.Int32BitsToSingle`) or as round-trip literals; Go's `strconv.ParseFloat(s, 32)` gives the float32 nearest a decimal parameter.

The two tests are `TestSlot_Csharp2_P04FloatsCompressed` and `TestSlot_Csharp2_P04FloatsCompressedNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `third_party/serialize.py/conformance/float.txt` and `double.txt`: read them in Go. Every record without `step` params is one field over the record's `bytes` (4 or 8 bytes, or fewer for the past-end refusals): each `expect bits = P` record decodes to the pattern `P` (32 bits for float, 64 for double) and encodes `P` back to the same bytes; each `expect refused non_finite_float` record returns `6` (`non_finite_float`) from the decode, and encoding its pattern returns `6`; each `expect refused past_end` record (too few bytes) returns `1` (`past_end`). The multi-step records (`param step = ...`) are not vectors for this card.
- `third_party/serialize.py/conformance/compressed_float.txt`: every record is one compressed field (`param min`, `param max`, `param res`) and its `bytes` form a whole packet (`CEIL8(wire_bits)` bytes, zero padding) unless it is a past-end refusal. Each `expect bits = P` record decodes to an integer that `Dequantize` turns into the float32 pattern `P`, and encoding that integer reproduces the bytes (`consumed` is `wire_bits`); `expect refused value_out_of_range` returns `4` (`value_out_of_range`) from the decode; `expect refused past_end` returns `1` (`past_end`); `compressed-float-refuse-decode-rounding-to-infinity` decodes to an integer whose `Dequantize` returns `6` (`non_finite_float`). The five `writer_input` records give a float32 input pattern whose `Quantize` must produce the record's integer. Worked declarations: `[0, 10]` at `0.01` has 1000 steps in 10 bits; `[-100, 100]` at `0.01` has 20000 steps in 15 bits; `[0, 8589934592]` at `1` is clamped to 4294967040 steps in 32 bits; `[0, 1]` at `10` is clamped to 1 step in 1 bit.
- `testdata/wire/compressed_probe.bin` (3 bytes `01 38 02`; `testdata/wire/compressed_probe.bits` holds `24`) is the golden of `CompressedProbe` in `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (1000 steps, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (10000 steps, 14 bits). Reading it field by field gives boundary integer 1 (value pattern `3c23d70b`) and offset integer 142 (value pattern `c09b74bc`) in 24 bits and passes the packet end; writing those two integers reproduces the 3 bytes, and quantizing the two decoded values gives the same integers.

Read the `.bin`, `.bits` and `.txt` files at test time (the test may hand their bytes to the code under test); do not hard-code them in the implementation.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Csharp2_P04FloatsCompressed` must also prove these refusals through the same codec:
- NaN bits (float32 `7fc00000`, and `7f800001`) and `+Inf` bits (float32 `7f800000`, float64 `7ff0000000000000`) return `6` (`non_finite_float`), on decode of their little-endian bytes and on encode of the pattern;
- a compressed integer of `steps + 1` returns `4` (`value_out_of_range`) on decode (for `[0, 10]` at `0.01`, the packet `e9 03` is 1001) and `5` (`invalid_value`) on encode;
- an off-range finite write: `Quantize` of `10.5` or `-0.5` over `[0, 10]` at `0.01` returns `5` (`invalid_value`), and `Quantize` of NaN returns `6` (`non_finite_float`);
- a whole packet with the wrong length returns `1` (`past_end`) when short (a float32 of 3 bytes) and `3` (`trailing_data`) when long (a float32 of 5 bytes); nonzero padding (`e8 07`: integer 1000 with bit 10 set, `[0, 10]` at `0.01`) returns `2` (`nonzero_padding`).

`TestSlot_Csharp2_P04FloatsCompressedNegativeControl`: copy `compressed_probe.bin` into `t.TempDir()` and write `steps + 1` into its `boundary` field (bits 0..9 become 1001: the copy is `e9 3b 02`), and require the field-by-field read of that copy to refuse at `boundary` with `4` (`value_out_of_range`), while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL CODES

Every trial method returns an `int`: `0` is success and every other code is exactly one refusal token from the standard, as BASE spells it:

| code | token | where BASE defines it |
|---|---|---|
| `1` | `past_end` | a read past the packet end: `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`GET_BITS`, exhaustion is a read failure); `third_party/serialize.py/conformance/bits.txt` line 154 (`expect refused past_end`) |
| `2` | `nonzero_padding` | nonzero unused bits in the final byte or in align padding: `docs/PACKET-WIRE-ALGORITHM.md` §3 (`END`) and §1.2 (`ALIGN_READ`); `third_party/serialize.py/conformance/end.txt` line 66, `align.txt` line 86 |
| `3` | `trailing_data` | a whole byte left after the object: `docs/PACKET-WIRE-ALGORITHM.md` §3 (`END`); `third_party/serialize.py/conformance/end.txt` lines 11 and 39 |
| `4` | `value_out_of_range` | READ side: a decoded value, step index or length above its declared range (the corpus's read name): `third_party/serialize.py/conformance/int.txt` line 89, `compressed_float.txt` line 110, `string.txt` line 121 |
| `5` | `invalid_value` | WRITE side: a caller value the declaration does not admit (`docs/SPEC.md` §5.1, the write-contract table: row 2 a `bits(N)` value wider than `N` bits, row 4 a `string(N)`/`bytes(N)` length past `N`, row 10 a compressed float off its range, whose "recommended name `invalid_value` on write" this card uses for every write refusal of a value) |
| `6` | `non_finite_float` | a NaN or an infinity: `docs/SPEC.md` §4.3 ("refuses one on its raw bits with the reason `non_finite_float`"); `third_party/serialize.py/conformance/float.txt`, `double.txt` line 106 |
| `7` | `embedded_nul` | a `0x00` among a string's used bytes: `third_party/serialize.py/conformance/string.txt` line 167; `docs/PACKET-WIRE-ALGORITHM.md` §3.6 (interior null) |
| `8` | `invalid_utf8` | used string bytes that are not well-formed UTF-8: `third_party/serialize.py/conformance/string.txt` line 212; `docs/PACKET-WIRE-ALGORITHM.md` §3.6 |

A whole-packet read of a packet that should be `L` bytes returns `1` when it has fewer than `L` bytes, `3` when it has more, and `2` when it has exactly `L` bytes and the final byte's unused high bits are not zero.

## TRIAL DRIVER CONTRACT (PUBLIC .NET CALL SURFACE)
The referee calls, on `Schema.P04FloatsCompressed` (compiled under .NET SDK 10.0.403), with whole packets:
- `public static int DecodeFloat32(byte[] source, uint[] pattern, int[] bits)` and `public static int DecodeFloat64(byte[] source, ulong[] pattern, int[] bits)` — on success set `pattern[0]` to the IEEE-754 bit pattern, `bits[0]` to `32` or `64`, and return `0`. Return `1` (`past_end`) if `source.Length` is below 4 or 8, `3` (`trailing_data`) if above; return `6` (`non_finite_float`) for a NaN or infinity pattern.
- `public static int EncodeFloat32(uint pattern, byte[] destination, int[] written, int[] bits)` and `public static int EncodeFloat64(ulong pattern, byte[] destination, int[] written, int[] bits)` — `destination` has 16 bytes. On success write the little-endian bytes, set `written[0]` to 4 or 8 and `bits[0]` to 32 or 64, and return `0`. Return `6` (`non_finite_float`) for a NaN or infinity pattern.
- `public static int DecodeCompressed(float min, float max, float resolution, byte[] source, ulong[] integer, int[] bits)` — on success set `integer[0]` to the step index, `bits[0]` to `wire_bits`, and return `0`. Return `1` (`past_end`) if `source.Length < (wire_bits + 7) / 8`, `3` (`trailing_data`) if greater, `2` (`nonzero_padding`) if the final byte's unused high bits are not zero; then `4` (`value_out_of_range`) if the step index is above `steps`.
- `public static int EncodeCompressed(float min, float max, float resolution, ulong integer, byte[] destination, int[] written, int[] bits)` — `destination` has 16 bytes. On success write the step index in `wire_bits` bits with zero padding, set `written[0] = (wire_bits + 7) / 8` and `bits[0] = wire_bits`, and return `0`. Return `5` (`invalid_value`) if `integer > steps`.

The test also calls these two (the referee does not):
- `public static int Dequantize(float min, float max, float resolution, ulong integer, float[] value)` — return `4` (`value_out_of_range`) if `integer > steps`, `6` (`non_finite_float`) if the decoded value is not finite, else set `value[0]` and return `0`.
- `public static int Quantize(float min, float max, float resolution, float value, ulong[] integer)` — return `6` (`non_finite_float`) for a NaN or infinity, `5` (`invalid_value`) for a finite value outside `[min, max]`, else set `integer[0]` and return `0`.

`steps` and `wire_bits` are computed from `min`, `max` and `resolution` exactly as THE STANDARD states (clamp included). Never throw.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`DecodeCompressed` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Describe the technical change only: the float and compressed float codecs, their refusals and the tests that prove them. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
