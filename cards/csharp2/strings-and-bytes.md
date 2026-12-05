---
language: csharp2
feature: strings and bytes
slot: p06-strings-bytes
base: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-0540c6c1-e4aa-409e-9950-5b14c591a7ed
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 99b28314f22a1879a28cd02a3815f48c0da5ef977db548a8b04a80beb1d2f642
---
tier: pro
BASE: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
PATHS: internal/codegen/csharp2/slot_p06-strings-bytes.go, internal/codegen/csharp2/runtime/slot_p06-strings-bytes.cs, internal/codegen/csharp2/slot_p06-strings-bytes_test.go, compiler/carries_csharp2_p06-strings-bytes.go
NEEDS: none
TEST: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/csharp2/
DONE-WHEN: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/csharp2/
TAGS: lang=csharp2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=96c68a4acdcec005f7b28826bc32ddd54cafb4eb

# csharp2-p06-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `csharp2` target is a Go generator under `internal/codegen/csharp2` (behind the build tag `schema_leg_csharp2`) with pre-wired slot stubs. This card fills the `p06-strings-bytes` slot and edits only the files in PATHS; touch no shared file.

What each PATHS file is at BASE:

- `internal/codegen/csharp2/runtime/slot_p06-strings-bytes.cs`: a stub, `namespace Schema { public static class P06StringsBytes { } }`.
- `internal/codegen/csharp2/slot_p06-strings-bytes.go`: `registerSlot("p06-strings-bytes", ...)` whose hook returns `unimplemented("p06-strings-bytes")`.
- `internal/codegen/csharp2/slot_p06-strings-bytes_test.go`: `TestSlot_Csharp2_P06StringsBytes` and `TestSlot_Csharp2_P06StringsBytesNegativeControl`, both `t.Fatalf("unimplemented: csharp2-p06-strings-bytes")`.
- `compiler/carries_csharp2_p06-strings-bytes.go`: a package comment and no registration.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `string(N)` and `bytes(N)` rows) and §4.7, and `docs/PACKET-WIRE-ALGORITHM.md` §1.2 (`ALIGN`), §1.3 (`PUT_BYTES`/`GET_BYTES`), §2.1 (`bits_required`), §2.4, §3 (`END`), §3.3 and §3.6.

- `string(N)` and `bytes(N)` ride as the length in `[0, N]` as a ranged integer (`bits_required(0, N)` bits, the bit length of `N`; zero bits when `N == 0`), then an align to the next byte boundary with zero padding bits, then the used bytes. Length 0 still aligns.
- Read: a length above `N` refuses (`value_out_of_range`); nonzero align padding refuses (`nonzero_padding`); a payload that runs past the end refuses (`past_end`). For `string` only, the used bytes are then checked: any `0x00` refuses (`embedded_nul`), then well-formed UTF-8 under Unicode Table 3-7 (overlong forms, UTF-8-encoded surrogates, code points above `10FFFF`, truncated sequences, bare continuation bytes and the bytes `0xFE`/`0xFF` refuse as `invalid_utf8`). `bytes` has neither check.
- Write: a payload longer than `N` refuses (`invalid_value`); a `string` payload with a `0x00` refuses (`embedded_nul`), then one that is not well-formed UTF-8 (`invalid_utf8`).
- A whole packet ends per §3 (`END`): no whole byte may follow the payload (`trailing_data`). The tokens and their numeric codes are in REFUSAL CODES below. The bit count of a packet is the length bits, the align padding and 8 bits per payload byte (`8 * packet length`, since the payload ends on a byte boundary).

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/csharp2/csharp2.go` (a shared file, outside PATHS) never calls a slot hook, and its `checkScalar` refuses every field kind other than `bool` and bare 8/16/32/64-bit integers (a `string`/`bytes` field is `the field kind is not yet supported`); the hook returns only an `error`, so it could not hand back source anyway. This card therefore cannot make `schema generate --lang csharp2` emit a string field. Do not try, do not edit `csharp2.go`, and do not add a separate generator entry point. `docs/PORT-CSHARP2.md` describes the finished port (`WriteStream`/`ReadStream`, `Write<Name>`/`Read<Name>` returning `bool`); the foundation at this base ships `BitWriter`/`BitReader` and `Utf8` in the emitted `Schema.cs` (`runtime.go`). None of them is part of this card's contract. `Generate` does emit every `runtime/*.cs` file (embedded by `runtime_slots.go`) beside `Schema.cs`, so the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/csharp2/runtime/slot_p06-strings-bytes.cs`: `namespace Schema`, `public static class P06StringsBytes` with the trial methods below. The referee compiles it with only its own `driver.cs` (a .NET 10 project with implicit usings disabled), without `Schema.cs`, so the file must use the `System` namespaces only (write its own `using` lines) and must not reference `BitWriter`, `BitReader`, `Utf8`, `Refused` or any other foundation type. In the test build it is compiled together with `Schema.cs` and every other `runtime/slot_*.cs` stub in `namespace Schema`, so declare no other namespace-level type: put any helper inside `P06StringsBytes`.
- `internal/codegen/csharp2/slot_p06-strings-bytes.go` registers `registerSlot("p06-strings-bytes", func(u *ir.Unit) error {...})`. `Generate` never calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_csharp2_p06-strings-bytes.go`: leave it without a registration. No carry key names a packet `string(N)`/`bytes(N)` field (the keys are the `carry*` constants in `compiler/carries.go`; `unbounded-text` and the text-list keys are table rules of `docs/SPEC-TABLES.md`), and registering one would claim a construct this card does not carry.
- `internal/codegen/csharp2/slot_p06-strings-bytes_test.go`: replace both failing stubs. Call `Generate` on a unit with no declarations (for example `&ir.Unit{Package: "trial"}`) to get `Schema.cs` and every runtime slot file, add a `Program.cs` that exercises `Schema.P06StringsBytes`, run it with `csharp2run(t, files)` from `foundation_test.go` (it builds and runs the program and fails the test if the program exits nonzero; it returns the program's combined output), and assert its output in Go. Read the fixtures in Go (`readFixture(t, "../../../testdata/wire/chat.bin")` and so on; the helper `hexBytes` formats bytes as a C# array initializer) and pass them in.

The two tests are `TestSlot_Csharp2_P06StringsBytes` and `TestSlot_Csharp2_P06StringsBytesNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the golden of `Chat` in `examples/Wire.schema`: `text string(MaxChatLength)`, and `MaxChatLength` is `256` (`examples/Constants.schema`). The length rides in 9 bits, 7 padding bits align it, then 11 payload bytes: decoding it as a `string` with `max = 256` gives the payload `wire parity` (`77 69 72 65 20 70 61 72 69 74 79`) and 104 bits, and encoding that payload reproduces the 13 bytes.
- `third_party/serialize.py/conformance/string.txt`: read it in Go and run every record through the whole-packet `string` surface. Its `param buffer_size = B` is serialize's buffer, so the schema bound is `N = B - 1` (`buffer_size 16` is `string(15)`: a 4-bit length, 4 padding bits). Each `expect value = ...` record decodes to that payload with `consumed` bits and encodes back to the same bytes; each `expect refused T` record returns the code of token `T` from REFUSAL CODES (`value_out_of_range` `4`, `nonzero_padding` `2`, `past_end` `1`, `embedded_nul` `7`, `invalid_utf8` `8`). Every record's bytes are a whole packet (no trailing byte), so the end check never changes a verdict.
- `bytes(N)` worked examples (whole packets, lowercase hex): `max = 8`, payload `00 ff 10` encodes to `03 00 ff 10` (32 bits), and the same packet decodes back; `max = 8`, a payload of 9 bytes refuses with `5` (`invalid_value`) on encode, and the packet `09` followed by 9 bytes refuses with `4` (`value_out_of_range`) on decode; `max = 2000` (`Block` in `examples/Wire.schema`, `MaxBlockSize = 2000`), the empty payload encodes to `00 00` (an 11-bit length, 5 padding bits; 16 bits). A `bytes` payload containing `00`, `c0 af` or `ff` is accepted.
- `third_party/serialize.py/conformance/bytes.txt` vectors bare aligned bytes with no length prefix; it is not a vector for this card's surface.

Read the `.bin`, `.bits` and `.txt` files at test time (the test may hand their bytes to the code under test); do not hard-code them in the implementation.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Csharp2_P06StringsBytes` must also prove these refusals through the same codec:
- an interior `0x00` in the used bytes of a `string` returns `7` (`embedded_nul`) (decode `05 68 65 00 6c 6f` with `max = 8`; encode `68 65 00 6c 6f`);
- the overlong UTF-8 `c0 af` returns `8` (`invalid_utf8`) (decode `02 c0 af`, encode `c0 af`, `max = 8`);
- a length one above `N` (`max = 8`) returns `5` (`invalid_value`) for a 9-byte payload on encode and `4` (`value_out_of_range`) on decode of the packet whose length field is 9;
- a trailing whole byte (`chat.bin` plus one `00` byte) returns `3` (`trailing_data`), a truncated payload (the first 12 bytes of `chat.bin`) returns `1` (`past_end`), and nonzero padding (`chat.bin` with bit 7 of its second byte set) returns `2` (`nonzero_padding`).

`TestSlot_Csharp2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, set byte 6 of the copy (the space, `20`, in the payload) to `00`, and require the `string` decode of that copy (`max = 256`) to return `7` (`embedded_nul`), while the unmodified copy decoded the same way succeeds. Never modify a checked-in fixture.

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
The referee calls, on `Schema.P06StringsBytes` (compiled under .NET SDK 10.0.403), with whole packets; `isString` selects `string(max)` (`true`) or `bytes(max)` (`false`), and `max >= 0`:
- `public static int Decode(bool isString, int max, byte[] source, byte[][] payload, int[] bits)` — on success set `payload[0]` to a new array holding the used bytes, `bits[0]` to the packet's bit count, and return `0`. Checks run in this order: too few bytes for the length field returns `1` (`past_end`); a length above `max` returns `4` (`value_out_of_range`); nonzero align padding returns `2` (`nonzero_padding`); a payload past the end returns `1` (`past_end`); for a string, a `0x00` in the used bytes returns `7` (`embedded_nul`), then malformed UTF-8 returns `8` (`invalid_utf8`); last, any byte after the payload returns `3` (`trailing_data`).
- `public static int Encode(bool isString, int max, byte[] payload, byte[] destination, int[] written, int[] bits)` — `destination` has `payload.Length + 16` bytes. On success write the packet, set `written[0]` to its length and `bits[0]` to its bit count, and return `0`. Return `5` (`invalid_value`) if `payload.Length > max`; for a string, then `7` (`embedded_nul`) for a `0x00` and `8` (`invalid_utf8`) for malformed UTF-8.

Never throw.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only: the string and bytes codecs, their refusals and the tests that prove them. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
