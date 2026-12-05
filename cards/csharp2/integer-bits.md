---
language: csharp2
feature: integer bits
slot: p02-int-bits
base: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
schema: https://github.com/mas-bandwidth/schema
revision: 5
cases_sha256: 1ea70fd5dcd30da371c331c18ef1e74a98a2ebc9134e27ec6c39bcbb4825098a
canary: sprint-cards-51660d10-17fd-4c68-8d08-881ebe64d113
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
PATHS: internal/codegen/csharp2/slot_p02-int-bits.go, internal/codegen/csharp2/runtime/slot_p02-int-bits.cs, internal/codegen/csharp2/slot_p02-int-bits_test.go, compiler/carries_csharp2_p02-int-bits.go
NEEDS: none
TEST: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P02IntBits(|NegativeControl)$" ./internal/codegen/csharp2/
DONE-WHEN: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P02IntBits(|NegativeControl)$" ./internal/codegen/csharp2/
TAGS: lang=csharp2 slot=p02-int-bits surface=packet wave=secondary base_sha=96c68a4acdcec005f7b28826bc32ddd54cafb4eb

# csharp2-p02-int-bits

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `csharp2` target is a Go generator under `internal/codegen/csharp2` (behind the build tag `schema_leg_csharp2`) with pre-wired slot stubs. This card fills the `p02-int-bits` slot and edits only the files in PATHS; touch no shared file.

What each PATHS file is at BASE:

- `internal/codegen/csharp2/runtime/slot_p02-int-bits.cs`: a stub, `namespace Schema { public static class P02IntBits { } }`.
- `internal/codegen/csharp2/slot_p02-int-bits.go`: `registerSlot("p02-int-bits", ...)` whose hook returns `unimplemented("p02-int-bits")`.
- `internal/codegen/csharp2/slot_p02-int-bits_test.go`: `TestSlot_Csharp2_P02IntBits` and `TestSlot_Csharp2_P02IntBitsNegativeControl`, both `t.Fatalf("unimplemented: csharp2-p02-int-bits")`.
- `compiler/carries_csharp2_p02-int-bits.go`: a package comment and no registration.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `bits(N)`, bare `intN`/`uintN` and `bool` rows) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.4 (`WRITE_SCALAR`) and §3 (`END`).

- A field of width `N` (`N` in `[1, 64]`) is `N` raw bits, LSB-first: bit `i` of the stream lives in byte `i/8` at bit position `i%8`. Fields follow each other with no padding, in declaration order.
- A field wider than 32 bits goes as two groups: the low 32 bits first, then the high `N - 32` bits (`PUT_VALUE`).
- `bool` is `N = 1`; a bare `uint8/16/32/64` is `N = 8/16/32/64`; a signed bare integer is cast to the same-width unsigned first, so its raw bits are the two's-complement pattern (a sign-extended value would corrupt the stream). This card's surface works on unsigned field values only.
- A write refuses a value that does not fit its width (`value >= 2^N` for `N < 64`) as `invalid_value`.
- A read of a whole packet refuses when the stream ends inside a field (`past_end`), when a whole byte follows the last field (`trailing_data`), and when the final byte's unused high bits are not zero (`nonzero_padding`) (§3, `END`). The packet is `CEIL8(total bits)` bytes exactly. The tokens and their numeric codes are in REFUSAL CODES below.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/csharp2/csharp2.go` (a shared file, outside PATHS) never calls a slot hook, and its `checkScalar` refuses every field kind other than `bool` and bare 8/16/32/64-bit integers (a `bits(N)` field is `the field kind is not yet supported`); the hook returns only an `error`, so it could not hand back source anyway. This card therefore cannot make `schema generate --lang csharp2` emit a `bits(N)` field. Do not try, do not edit `csharp2.go`, and do not add a separate generator entry point. `docs/PORT-CSHARP2.md` describes the finished port (`WriteStream`/`ReadStream`, `Write<Name>`/`Read<Name>` returning `bool`); the foundation at this base ships `BitWriter`/`BitReader` in the emitted `Schema.cs` (`runtime.go`), which throw `Refused`/`InvalidValue`. Neither is part of this card's contract. `Generate` does emit every `runtime/*.cs` file (embedded by `runtime_slots.go`) beside `Schema.cs`, so the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/csharp2/runtime/slot_p02-int-bits.cs`: `namespace Schema`, `public static class P02IntBits` with the trial methods below. The referee first compiles the slot with its own `driver.cs` in an isolated .NET 10 project with implicit usings disabled, so the file must use the `System` namespaces only (write its own `using` lines) and must not reference `BitWriter`, `BitReader`, `Refused` or any other foundation type. The referee also calls `Generate` on a unit with no declarations, compiles every emitted C# file together, and calls both `P02IntBits.Encode` and `P02IntBits.Decode` in that assembly. The generated assembly includes `Schema.cs` and the other runtime files in `namespace Schema`, so declare no other namespace-level type: put any helper type or method inside `P02IntBits` (nested and private is fine).
- `internal/codegen/csharp2/slot_p02-int-bits.go` registers `registerSlot("p02-int-bits", func(u *ir.Unit) error {...})`. `Generate` never calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_csharp2_p02-int-bits.go`: leave it without a registration. No carry key names a packet `bits(N)` field (the keys are the `carry*` constants in `compiler/carries.go`), and registering one would claim a construct this card does not carry.
- `internal/codegen/csharp2/slot_p02-int-bits_test.go`: replace both failing stubs. Call `Generate` on a unit with no declarations (for example `&ir.Unit{Package: "trial"}`) to get `Schema.cs` and every runtime slot file, add a `Program.cs` that exercises `Schema.P02IntBits`, run it with `csharp2run(t, files)` from `foundation_test.go` (it builds and runs the program and fails the test if the program exits nonzero; it returns the program's combined output), and assert its output in Go. Read the fixtures in Go (`readFixture(t, "../../../testdata/wire/probebits.bin")` and so on; the helper `hexBytes` formats bytes as comma-separated literals for a C# array initializer) and pass them in.

The two tests are `TestSlot_Csharp2_P02IntBits` and `TestSlot_Csharp2_P02IntBitsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the golden of `ProbeBits` in `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, `sensor uint32 | min = 0, max = 4294967295`, `nonce uint64 | min = 0, max = 18446744073709551615`. The two full-range fields span their whole storage type, so their wire is exactly 32 and 64 raw bits: decode the packet with widths `9, 33, 64, 32, 64`. It must give small=511, boundary=8589934591, wide=18364758544493064720, sensor=4294967295, nonce=18446744073709551615 and 202 bits, and encoding those values must reproduce the 26 bytes.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema). Decoding it must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164 and 156 bits, and encoding those values must reproduce the 20 bytes.
- `third_party/serialize.py/conformance/bits.txt`: each record is a single field (`param bits = N`) over the record's `bytes`. Read the file in Go and run every record through the whole-packet surface: each `expect value = V` record with `writer canonical` decodes to `V` with `consumed` bits and encodes `V` back to the same bytes; each `expect refused past_end` record (the bytes end inside the field) returns `1` (`past_end`); and `bits-1-reader-ignores-trailing-bits` (bytes `FF`, a 1-bit field whose final byte has unused bits set; serialize reads it as a stream without an end check) must return `2` (`nonzero_padding`) from the whole-packet `Decode`.

Assert every field value, the bit count and the bytes; a test that only copies bytes proves nothing. Read the `.bin`, `.bits` and `.txt` files at test time (the test may hand their bytes to the code under test); do not hard-code them in the implementation.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Csharp2_P02IntBits` must also prove these refusals through the same codec:
- a truncated packet (the first 25 bytes of `probebits.bin`) returns `1` (`past_end`);
- a trailing whole byte (`probebits.bin` plus one `00` byte) returns `3` (`trailing_data`);
- nonzero padding: `bench_bits.bin` ends with 4 unused bits (156 bits in 20 bytes); with bit 7 of its last byte set it returns `2` (`nonzero_padding`);
- a write of a value that does not fit its width returns `5` (`invalid_value`) (for example `512` in a 9-bit field, `2^33` in a 33-bit field, `4294967296` in a 32-bit field), while the largest value of each width encodes.

`TestSlot_Csharp2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, and require the decode of that copy (widths `9, 33, 64, 32, 64`) to return `1` (`past_end`), while the unmodified copy decoded the same way succeeds. Never modify a checked-in fixture.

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
The referee calls, on `Schema.P02IntBits` (compiled under .NET SDK 10.0.403):
- `public static int Decode(int[] widths, byte[] source, ulong[] values, int[] bits)` — `widths` lists the field widths in declaration order and `values` has the same length. On success set `values[i]` to field `i` (the raw unsigned bits), set `bits[0]` to the sum of the widths, and return `0`. Return `5` (`invalid_value`) if any width is outside `[1, 64]`; otherwise return `1` (`past_end`) if `source.Length < (sum + 7) / 8`, `3` (`trailing_data`) if `source.Length > (sum + 7) / 8`, and `2` (`nonzero_padding`) if the final byte's unused high bits are not zero.
- `public static int Encode(int[] widths, ulong[] values, byte[] destination, int[] written, int[] bits)` — `destination` has at least `(sum + 7) / 8 + 8` bytes. On success write the packet LSB-first with zero high padding bits into `destination[0..written[0]-1]`, set `written[0] = (sum + 7) / 8` and `bits[0]` to the sum of the widths, and return `0`. Return `5` (`invalid_value`) if any width is outside `[1, 64]` or any `values[i]` does not fit `widths[i]` bits.

Field widths may vary between calls. For either method, when every width is valid the caller guarantees that their sum is at most `int.MaxValue`, so the total number of bits fits in `bits[0]`. Compute the rounded byte count without overflowing the addition. The referee observes the exact integer status and, on success, the returned bit count and decoded values or encoded length and bytes.

Never throw and never clamp.

## PUBLIC TEXT

Describe the technical change only: the raw-bits codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
