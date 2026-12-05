---
language: java2
feature: strings and bytes
slot: p06-strings-bytes
base: 70fdd43492804abd52db2d1023b802ead400d023
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-b53bd17e-3ebd-4103-afbc-efb6a5e4f892
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 99b28314f22a1879a28cd02a3815f48c0da5ef977db548a8b04a80beb1d2f642
---
tier: pro
BASE: 70fdd43492804abd52db2d1023b802ead400d023
PATHS: internal/codegen/java2/slot_p06-strings-bytes.go, internal/codegen/java2/runtime/slot_p06-strings-bytes.java, internal/codegen/java2/slot_p06-strings-bytes_test.go, compiler/carries_java2_p06-strings-bytes.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/java2/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/java2/
TAGS: lang=java2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=70fdd43492804abd52db2d1023b802ead400d023

# java2-p06-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `java2` target is a Go generator under `internal/codegen/java2` (behind the build tag `schema_leg_java2`) with pre-wired slot stubs. This card fills the `p06-strings-bytes` slot and edits only the files in PATHS; touch no shared file.

At BASE the four PATHS files are stubs: `runtime/slot_p06-strings-bytes.java` is only `package schema;` and a comment; `slot_p06-strings-bytes.go` registers a hook that returns `UnimplementedSlot("p06-strings-bytes")`; `slot_p06-strings-bytes_test.go` holds two tests that call `t.Fatalf("unimplemented: java2-p06-strings-bytes")`; `compiler/carries_java2_p06-strings-bytes.go` is an empty `package compiler` file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `string(N)`/`bytes(N)` row), §4.7 and §5, and `docs/PACKET-WIRE-ALGORITHM.md` §1.2 (`ALIGN`), §1.3 (`PUT_BYTES`/`GET_BYTES`), §2.4, §3.2 (`GET_RANGED`), §3.3, §3.6 (`string(N)` content) and §3 (`END`); the oracle rules are §6.

- `string(N)` and `bytes(N)` ride as `PUT_RANGED(length, 0, N)` (the length in `bits_required(0, N)` bits, the bit length of N; zero bits when N is 0), then an align to the next byte boundary inside the byte primitive (zero bits; a length of 0 still aligns), then the `length` used bytes. Bits are LSB-first: bit `i` of the packet is bit `i % 8` of byte `i / 8`.
- Read, in stream order: the length (exhaustion refuses); a length above N refuses (`value_out_of_range`, never clamped); the align padding must be zero (`nonzero_padding`); the payload must be present (exhaustion refuses, `past_end`); for `string` only, then **interior null** (any `0x00` among the used bytes refuses, `embedded_nul`) checked over the whole payload **before** **UTF-8** (well-formed under Unicode Table 3-7: overlongs, encoded surrogates, code points above `10FFFF`, truncated sequences, bare continuations and the bytes `0xFE`/`0xFF` refuse, `invalid_utf8`). `bytes` runs neither text check. Then §3 `END`: no whole byte may follow (`trailing_data`), and the final byte's unused bits must be zero (`nonzero_padding`). Exhaustion anywhere is `past_end`.
- Write: a length above N refuses (`value_out_of_range`); for `string`, an interior `0x00` refuses (`embedded_nul`), then ill-formed UTF-8 refuses (`invalid_utf8`) (the same order as the read). The logical bit count is the length bits plus the align bits plus 8 per used byte.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/java2/java2.go` (a shared file, outside PATHS) emits only one marker class per schema file (package, `PROTOCOL_ID`) and never calls a slot hook, so this card cannot make `schema generate --lang java2` emit a `string(N)` field. Do not try, and do not edit `java2.go`. The generated `Write<Name>`/`Read<Name>` API that `docs/PORT-JAVA2.md` describes is not part of this card; the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/java2/runtime/slot_p06-strings-bytes.java`: `package schema;` with a package-private `final class P06` holding the trial methods below. The referee compiles it with only its own `Driver.java` (`javac --release 21 -encoding UTF-8 -d classes Driver.java slot_p06-strings-bytes.java`), without the foundation runtime, so the file must use `java.*` only and must not reference `schema.BitReader`, `schema.BitWriter`, `schema.Utf8`, `Refused` or any other runtime class. Keep every class in it non-`public` (the file name is not a class name). Write the UTF-8 check yourself or use a `java.nio.charset.CharsetDecoder` with `CodingErrorAction.REPORT` for both malformed and unmappable input (`new String(bytes, UTF_8)` replaces bad input silently and is not a check).
- `internal/codegen/java2/slot_p06-strings-bytes.go` registers `registerSlot("p06-strings-bytes", func() error {...})`. Nothing calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_java2_p06-strings-bytes.go`: leave it without a registration. The `carry*` constants in `compiler/carries.go` are table-wire rules (`unbounded-text`, `text-list` and the others are `docs/SPEC-TABLES.md` constructs, not the packet `string(N)`), and registering one would claim a construct this card does not carry.
- `internal/codegen/java2/slot_p06-strings-bytes_test.go`: replace both failing stubs. `java2run` (in `foundation_test.go`) compiles only the runtime and a default-package `Main`, which cannot reach the package-private `schema.P06`, so add a small helper in this test file (pick names that do not collide with the package's existing `writeTestFile`, `fixturePath`, `fixtureBytes`, `fixtureBits`, `hexOf`, `keysOf` and `hexUtilSrc`) following `java2run`'s pattern: in `t.TempDir()`, write the slot file (read from `runtime/slot_p06-strings-bytes.java` in the package directory) and a test main in `package schema` (for example `schema/SlotMain.java`), compile with `javac --release 21 -encoding UTF-8 -d classes ...`, run `java -cp classes schema.SlotMain`, and assert its output in Go. Pass fixture paths or bytes as arguments or files; `fixtureBytes(t, "wire", "chat.bin")`/`fixtureBits(t, "wire", "chat.bits")` read `testdata/`. The conformance corpus is outside `testdata/`: from the package directory it is `../../../third_party/serialize.py/conformance/string.txt`. Keep the build and run under a timeout as `java2run` does; compile once per test and run every vector through one JVM.

The two tests are `TestSlot_Java2_P06StringsBytes` and `TestSlot_Java2_P06StringsBytesNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the `Chat` type of `examples/Wire.schema`, `text string(MaxChatLength)` with `MaxChatLength = 256` (`examples/Constants.schema`): a 9-bit length (11), 7 zero align bits, then the 11 bytes of `wire parity`. Decoding gives exactly that text and 104 bits; writing it reproduces the 13 bytes.
- `third_party/serialize.py/conformance/string.txt`: 53 records, all `operation string`. Format: records separated by blank lines, `#` lines are comments; each record has `operation string`, `name <name>`, `param buffer_size = B`, `bytes <hex pairs>` (uppercase pairs separated by spaces; the line may be just `bytes` for an empty stream), then `expect value = <hex pairs>` (the used bytes; empty after `=` for the empty string) with `consumed <bits>` and `writer canonical`, or `expect refused <reason>`. A record with `buffer_size = B` is a whole one-field packet of `string(N)` with N = B - 1. Every accepted record must decode to its value and `consumed` bits and re-encode to the same bytes; every refusal must refuse with the code of its reason in REFUSAL CODES below (`past_end` `1`, `value_out_of_range` `2`, `nonzero_padding` `4`, `embedded_nul` `6`, `invalid_utf8` `7`).
- `bytes(N)` vectors (whole packets, lowercase hex): `bytes(15)` with payload `00 c0 af` is `0300c0af` (32 bits; no text check, so the NUL and the overlong are accepted); `bytes(2000)` (the `Block` type's `bytes(MaxBlockSize)`, `MaxBlockSize = 2000`) with payload `01 02 03` is `0300010203` (an 11-bit length, 5 align bits, 40 bits in all); `bytes(9)` packet `0a` refuses as `value_out_of_range` (length 10 above 9). `third_party/serialize.py/conformance/bytes.txt` is classic `serialize_bytes` (a fixed count after some preceding bits, no length prefix), not a `bytes(N)` field; this card does not use it.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Java2_P06StringsBytes` must also prove these refusals through the same codec, on read and on write:
- interior `0x00` in the used bytes, `embedded_nul` (the `embedded_nul` records of `string.txt`; on write, `string(15)` payload `61 00 62` refuses);
- overlong UTF-8 `0xC0 0xAF`: the `string(15)` packet `02c0af` refuses as `invalid_utf8` on read, and the payload `c0 af` refuses on write (`string.txt` has the neighbouring overlongs `string-refuse-overlong-two-byte-nul`, `02 C0 80`, and `string-refuse-overlong-two-byte-slash`, `02 C1 AF`);
- a length one above N, `value_out_of_range` (`string.txt` `string-refuse-length-one-past-the-buffer`; on write, a 10-byte payload for `string(9)` and for `bytes(9)` refuses).

`TestSlot_Java2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, replace one used string byte with `0x00` (for example byte 6 of the file, the space in `wire parity`), and require the `Chat` read of that copy (`P06.decode(true, 256, ...)`, or a test helper over it) to refuse as `embedded_nul`, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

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
The referee calls, on `schema.P06`. The referee's own `Driver.java` is `package schema;`, so it reaches the package-private class; declare the methods below `static` with no access modifier or `public`. It returns the codes of REFUSAL CODES: `1`, `2`, `4`, `5`, `6`, `7`. `encode` refuses its out-of-contract inputs in every build (this trial surface does not use Java's debug-assert write mechanism of `docs/SPEC.md` §5.1).
- `static int decode(boolean isString, int max, byte[] in, byte[][] payload, int[] bits)` — `in` is one whole packet of `string(max)` (`isString`) or `bytes(max)`. Refuse in the stream order of THE STANDARD; on success set `payload[0]` to a new array holding exactly the used bytes, `bits[0]` to the logical bit count, and return `0`.
- `static int encode(boolean isString, int max, byte[] payload, byte[] out, int[] nout, int[] bits)` — `out.length` is a multiple of 8, at least the packet size, and zero-filled. Return `2` (`value_out_of_range`) if `payload.length > max`; for `isString`, `6` (`embedded_nul`) if a byte is `0x00`, then `7` (`invalid_utf8`) if the payload is not well-formed UTF-8. On success write the packet into `out[0..nout[0]-1]`, set `nout[0] = (bits + 7) / 8` and `bits[0]` to the logical bit count, and return `0`.
`max` is in `[0, 2^31 - 1]`. Never throw and never clamp.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only: the string and bytes codecs, their refusals and the tests that prove them. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
