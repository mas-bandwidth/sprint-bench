---
language: java2
feature: integer bits
slot: p02-int-bits
base: 70fdd43492804abd52db2d1023b802ead400d023
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: aac7d53718670b408e1cbe6dd769ad4bd3cd45691a6e04f6eae0a7e8d3d18279
canary: sprint-cards-40e78744-d055-4948-85ef-47c6f1136746
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 70fdd43492804abd52db2d1023b802ead400d023
PATHS: internal/codegen/java2/slot_p02-int-bits.go, internal/codegen/java2/runtime/slot_p02-int-bits.java, internal/codegen/java2/slot_p02-int-bits_test.go, compiler/carries_java2_p02-int-bits.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P02IntBits(|NegativeControl)$" ./internal/codegen/java2/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P02IntBits(|NegativeControl)$" ./internal/codegen/java2/
TAGS: lang=java2 slot=p02-int-bits surface=packet wave=secondary base_sha=70fdd43492804abd52db2d1023b802ead400d023

# java2-p02-int-bits

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `java2` target is a Go generator under `internal/codegen/java2` (behind the build tag `schema_leg_java2`) with pre-wired slot stubs. This card fills the `p02-int-bits` slot and edits only the files in PATHS; touch no shared file.

At BASE the four PATHS files are stubs: `runtime/slot_p02-int-bits.java` is only `package schema;` and a comment; `slot_p02-int-bits.go` registers a hook that returns `UnimplementedSlot("p02-int-bits")`; `slot_p02-int-bits_test.go` holds two tests that call `t.Fatalf("unimplemented: java2-p02-int-bits")`; `compiler/carries_java2_p02-int-bits.go` is an empty `package compiler` file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the field table) and §4.6, and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`, groups wider than 32), §2.4 (`WRITE_SCALAR`), §3.3 (`READ_SCALAR`) and §3 (`END`); the oracle rules are §6.

- `bits(N)` is `PUT_VALUE(value, N)` with N in [1, 64]; a bare `intN`/`uintN` is exactly N raw bits (a signed value is cast to the same-width unsigned first: sign extension corrupts the stream); a `bool` is one bit. A full-range ranged integer such as `uint32 | min = 0, max = 4294967295` costs `bits_required` = 32 bits and is byte-identical to a bare `uint32`.
- The stream is LSB-first: bit `i` of the packet is bit `i % 8` of byte `i / 8`. A field wider than 32 bits is written as its low 32 bits first, then the high `N - 32` bits. Fields follow each other with no padding.
- A read refuses exhaustion mid-field (the check `bits_read + n <= 8 * num_bytes` runs before the bits are taken). A whole packet ends per §3 `END`: the final byte's unused high bits must be zero and no whole byte may follow the last field. A write refuses a value that does not fit its declared width; it never truncates.
- The logical bit count of a packet is the sum of its field widths; the packet is `ceil(bits / 8)` bytes.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/java2/java2.go` (a shared file, outside PATHS) emits only one marker class per schema file (package, `PROTOCOL_ID`) and never calls a slot hook, so this card cannot make `schema generate --lang java2` emit a `bits(N)` field. Do not try, and do not edit `java2.go`. The generated `Write<Name>`/`Read<Name>` API that `docs/PORT-JAVA2.md` describes is not part of this card; the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/java2/runtime/slot_p02-int-bits.java`: `package schema;` with a package-private `final class P02` holding the trial methods below. The referee compiles it with only its own `Driver.java` (`javac --release 21 -encoding UTF-8 -d classes Driver.java slot_p02-int-bits.java`), without the foundation runtime, so the file must use `java.*` only and must not reference `schema.BitReader`, `schema.BitWriter`, `Refused` or any other runtime class. Keep every class in it non-`public` (the file name is not a class name). Java's `long` holds an unsigned 64-bit value as its bit pattern: use `Long.toUnsignedString`, `Long.parseUnsignedLong` and `Long.compareUnsigned` where the sign bit matters, and `>>>`, never `>>`.
- `internal/codegen/java2/slot_p02-int-bits.go` registers `registerSlot("p02-int-bits", func() error {...})`. Nothing calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_java2_p02-int-bits.go`: leave it without a registration. No carry key names a packet `bits(N)`, bare integer or `bool` (the keys are the `carry*` constants in `compiler/carries.go`, all table-wire rules), and registering one would claim a construct this card does not carry.
- `internal/codegen/java2/slot_p02-int-bits_test.go`: replace both failing stubs. `java2run` (in `foundation_test.go`) compiles only the runtime and a default-package `Main`, which cannot reach the package-private `schema.P02`, so add a small helper in this test file following `java2run`'s pattern: in `t.TempDir()`, write the slot file (read from `runtime/slot_p02-int-bits.java` in the package directory) and a test main in `package schema` (for example `schema/SlotMain.java`), compile with `javac --release 21 -encoding UTF-8 -d classes ...`, run `java -cp classes schema.SlotMain`, and assert its output in Go. Pass fixture paths or bytes as arguments or files; `fixtureBytes(t, "wire", "probebits.bin")`/`fixtureBits(t, "wire", "probebits.bits")` read `testdata/`. Keep the build and run under a timeout as `java2run` does.

The two tests are `TestSlot_Java2_P02IntBits` and `TestSlot_Java2_P02IntBitsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Read each fixture, assert every field value (not only the bytes), write the values back and require the same bytes and the same bit count as the `.bits` file.

- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the `ProbeBits` type of `examples/Wire.schema`: field widths 9, 33, 64, 32, 64 in that order (`small bits(9)`, `boundary bits(33)`, `wide bits(64)`, `sensor uint32 | min = 0, max = 4294967295`, `nonce uint64 | min = 0, max = 18446744073709551615`). Decoding it gives exactly small=511, boundary=8589934591, wide=18364758544493064720, sensor=4294967295, nonce=18446744073709551615 (unsigned decimal).
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order, a field wider than 32 bits low 32 bits first. Decoding it gives exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values reproduces the 20 bytes.
- A one-bit field is a `bool`: widths `1,1,1` with values 1, 0, 1 encode to the packet `05` (3 bits).

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Java2_P02IntBits` must also prove these refusals through the same codec:
- a truncated packet: `probebits.bin` without its last byte refuses as `past_end` (a field runs past the end);
- nonzero padding: `probebits.bin` with bit 7 of its last byte set refuses as `nonzero_padding` (202 bits leave 6 unused bits in byte 25);
- a trailing whole byte: `probebits.bin` plus one `00` byte refuses as `trailing_data`;
- a write of a value that does not fit its width refuses as `value_out_of_range`: `small` = 512 in 9 bits, and `sensor` = 4294967296 in 32 bits.

`TestSlot_Java2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, and require the ProbeBits read of that copy to refuse, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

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
The referee calls, on `schema.P02`. The referee's own `Driver.java` is `package schema;`, so it reaches the package-private class; declare the methods below `static` with no access modifier or `public`.
- `static int decode(int[] widths, byte[] in, long[] values)` — `widths` are the field widths in declaration order and `values.length == widths.length`. On success store each field's value (unsigned, as a 64-bit pattern) in `values[i]` and return `0`. Refuse, in this order: `2` (`value_out_of_range`) if any width is outside [1, 64]; `1` (`past_end`) if the packet holds fewer than `sum(widths)` bits; `5` (`trailing_data`) if `in.length > (sum(widths) + 7) / 8` (a whole byte follows the last field); `4` (`nonzero_padding`) if the final byte's unused high bits are not zero.
- `static int encode(int[] widths, long[] values, byte[] out, int[] nout, int[] bits)` — `out.length` is a multiple of 8 and at least `(sum(widths) + 7) / 8`, and is zero-filled. On success write the packet LSB-first with zero padding bits into `out[0..nout[0]-1]`, set `nout[0] = (sum(widths) + 7) / 8` and `bits[0] = sum(widths)`, and return `0`. Return `2` (`value_out_of_range`) if any width is outside [1, 64] or any `values[i]` does not fit in `widths[i]` bits, read as an unsigned 64-bit pattern: for a width below 64, `values[i] >>> width != 0` refuses, so a negative `long` refuses (a width of 64 admits every `long`). `widths` is never empty.
Never throw and never clamp. A decimal value above 2^64 - 1 cannot reach `encode`; the referee refuses it as `value_out_of_range` itself.

## PUBLIC TEXT

Describe the technical change only: the raw-bits codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
