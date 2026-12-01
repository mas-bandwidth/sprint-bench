---
language: cpp2
feature: strings and bytes
slot: p06-strings-bytes
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-2961d71f-3bdb-4434-bb10-c61d44ffa466
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p06-strings-bytes.go, internal/codegen/cpp2/runtime/slot_p06-strings-bytes.hpp, internal/codegen/cpp2/slot_p06-strings-bytes_test.go, compiler/carries_cpp2_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

# p06-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69, the clean-room C++20 target `cpp2` (`docs/PORT-CPP2.md`) under `//go:build schema_leg_cpp2`, package `internal/codegen/cpp2`. The four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/cpp2/slot_p06-strings-bytes.go` calls `registerSlot("p06-strings-bytes", unimplementedSlot("p06-strings-bytes"))`. A `slotHook` is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. `emitFieldCode` in `cpp2.go` (a shared file outside PATHS) refuses a `string(N)`/`bytes(N)` field as a named follow-on, and this card does not change that: `Generate` cannot be used for a string schema here, so the vectors exercise the slot's runtime codec directly. Make the hook return `nil` (for example `registerSlot("p06-strings-bytes", func() error { return nil })`); nothing else in this file is required.
- `internal/codegen/cpp2/runtime/slot_p06-strings-bytes.hpp` is an empty header (`#pragma once` and comments). It is embedded (`runtimeSlotHeaders` in `foundation_test.go` embeds `runtime/*.hpp`), `cpp2_runtime.hpp` `#include`s it at global scope after namespace `cpp2rt` closes, beside the 35 other slot headers, and the foundation oracle compiles it. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/cpp2/slot_p06-strings-bytes_test.go` holds `TestSlot_Cpp2_P06StringsBytes` and `TestSlot_Cpp2_P06StringsBytesNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_cpp2_p06-strings-bytes.go` is an empty `package compiler` file (build tag `schema_leg_cpp2`). Packet strings are not a table construct of the carries gate, and `Generate` still refuses them, so leave it without a `registerCarried` call (a comment is fine).

## THE STANDARD

Read `docs/PORT-CPP2.md` ("THE RUNTIME", "THE SLOTS", "THE HARNESS"), `docs/SPEC.md` §4.3, §4.7 and §5, and `docs/PACKET-WIRE-ALGORITHM.md` §0, §1.1, §1.2 (ALIGN), §1.3 (BYTES), §2.1 (bits_required), the `string(N)`/`bytes(N)` rows of §2.4 and §3.3, §3 (READ_PACKET and END), §3.2 (GET_RANGED), §3.6 (string content) and §6. Read expected bytes and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- `string(N)` and `bytes(N)` ride as `PUT_RANGED(length, 0, N)` (`bits_required(0, N)` = `bitlen(N)` bits; `N == 0` is zero bits), then ALIGN to the next byte boundary with zero bits (also for length 0), then the `length` used bytes.
- Read: a length above `N` refuses; nonzero align padding refuses; a payload past the end refuses. Then, for `string` only, an interior `0x00` anywhere in the used bytes refuses, and then ill-formed UTF-8 (Unicode Table 3-7: overlongs, encoded surrogates, code points above U+10FFFF, truncated sequences, bare continuations, `0xF8`..`0xFF`) refuses. `bytes` has neither text check. Reject, never clamp.
- Write: this target refuses (it does not assert) a length above `N`, and for `string` an interior `0x00` or ill-formed UTF-8.

## THE TASK

1. Runtime: `internal/codegen/cpp2/runtime/slot_p06-strings-bytes.hpp`. Use only standard headers such as `<cstdint>` and `<cstddef>`, never `cpp2_runtime.hpp` (so not `cpp2rt::utf8Valid` either), because the trial driver compiles this header alone and `cpp2_runtime.hpp` already includes it. It must compile clean under `c++ -std=c++20 -O1 -Wall -Werror`, alone and inside `cpp2_runtime.hpp` beside the other slot headers. Keep helper names out of the global namespace (for example `namespace p06 { ... }`; `cpp2rt` and the other slots' names are taken). Define `p06_decode` and `p06_encode` at global scope as `extern "C" inline`: `inline` keeps them legal when `cpp2_runtime.hpp` lands in more than one translation unit, and the trial driver's own `extern "C"` declarations redeclare the same functions. Provide:
   - a small LSB-first bit writer and reader over a byte buffer (your own names) with ranged length, ALIGN and BYTES operations, so the test can read one field from a stream without the packet END check;
   - your own strict UTF-8 validator;
   - `p06_decode` and `p06_encode` with the exact signatures in the trial contract below, built on those helpers.
2. Test: `internal/codegen/cpp2/slot_p06-strings-bytes_test.go`. Use the package's `cpp2run(t, dir, binArgs...)` from `foundation_test.go`. It compiles `dir/main.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -I dir`, runs the binary with `binArgs` and a 60-second timeout, and fails the test on a nonzero exit. In a `t.TempDir()`, write the header (read it from `runtimeSlotHeaders` at `runtime/slot_p06-strings-bytes.hpp`) and a `main.cpp` that includes it, reads the fixture paths it gets as arguments, and exits nonzero on any failed check. The package directory is the test's working directory, so the fixtures are at `../../../testdata/wire/` and `../../../third_party/serialize.py/conformance/`. Keep `t.Parallel()`, and use no network or real time beyond `cpp2run`'s timeout.

Positive vectors:
- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the golden of `Chat` in `examples/Wire.schema`: `text string(MaxChatLength)`, where `MaxChatLength = 256` is in `examples/Constants.schema`, so the length takes 9 bits, then 7 bits of align padding, then the used bytes. Decoding must give the 11-byte text `wire parity` and 104 bits, through your reader and through `p06_decode` with `max` 256; writing that text must reproduce the 13 bytes and 104 bits, through your writer and through `p06_encode`.
- The classic serialize corpora in `third_party/serialize.py/conformance/` (`docs/PACKET-WIRE-ALGORITHM.md` §6 row 4). Each file is records separated by blank lines; `#` lines are comments. A record has `operation <op>`, `name <name>`, zero or more `param <key> = <value>` lines, `bytes <hex byte pairs, space separated, uppercase, possibly none>`, then `expect value = <hex byte pairs, possibly none>` or `expect refused <reason>`, then (for accepted records) `consumed <bits>` and optionally `writer canonical`. A record is one field read from the start of the stream, not a packet: bits after `consumed` are never checked. Run every record of:
  - `string.txt` (`operation string`, param `buffer_size`): the field is `string(N)` with `N = buffer_size - 1` (a `buffer_size` of 16 is a 4-bit length; a `buffer_size` of 1 is `N = 0`, a zero-bit length). An `expect value` record must accept with exactly those used bytes and `consumed`; `value_out_of_range` is a length above `N`; `nonzero_padding` is nonzero align padding; `past_end` is exhaustion; `embedded_nul` is an interior `0x00`; `invalid_utf8` is ill-formed UTF-8. Map each to your own refusal and check it is that one. For an accepted record marked `writer canonical`, write the value back and compare the bytes.
  - `bytes.txt` (`operation bytes`, params `preceding_bits` and `count`): read `preceding_bits` bits (any value) first, then BYTES of exactly `count` bytes (no length field; ALIGN still runs, also for `count` 0). An `expect value` record must accept with those bytes and `consumed` (which includes the preceding bits); `nonzero_padding` and `past_end` are refusals as above. For an accepted record marked `writer canonical`, write the preceding bits (the same values) and the bytes, and compare.

Refusals (each must refuse): `p06_decode` of a string whose used bytes hold an interior `0x00`; of the overlong UTF-8 `c0 80`; of a length one above `N` (for example `max` 10 with a length field of 11); a whole trailing byte after the payload; `p06_encode` of an 11-byte payload with `max` 10, of a string payload holding `0x00`, and of `c0 80` as a string. The same `c0 80` and `00` payloads are accepted as `bytes`.

NegativeControl: copy `chat.bin` into `t.TempDir()`, overwrite one used text byte in the copy with `0x00`, pass the copy to the program, and require the string read to refuse with `embedded_nul`. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee builds its own `driver.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -DP03_HEADER_INCLUDED -include slot_p06-strings-bytes.hpp` (the macro is inert for this slot), using only `internal/codegen/cpp2/runtime/slot_p06-strings-bytes.hpp` from your tree. The driver declares the two functions below with `extern "C"` and runs one observation per process. The header must provide exactly:
  - `extern "C" int p06_decode(int is_string, uint64_t max, const unsigned char *in, size_t n, unsigned char *payload, size_t cap, size_t *len, int *bits);`
  - `extern "C" int p06_encode(int is_string, uint64_t max, const unsigned char *payload, size_t len, unsigned char *out, size_t cap, size_t *nout, int *bits);`
- Return codes. Every function returns `0` on success, or one of these codes, each naming exactly one refusal token from the standard at this base (the driver prints `refuse <token>`; any other return value fails the observation):

  | code | token | where the token is defined at this base |
  |---|---|---|
  | `1` | `past_end` | a read past the packet end: `third_party/serialize.py/conformance/bits.txt` (`expect refused past_end`), `docs/PACKET-WIRE-ALGORITHM.md` §1.1 GET_BITS exhaustion |
  | `2` | `nonzero_padding` | a set bit among the final byte's unused bits, or nonzero align padding: `third_party/serialize.py/conformance/end.txt` header and `align.txt`, `docs/PACKET-WIRE-ALGORITHM.md` §1.2 and §3 END |
  | `3` | `trailing_data` | a whole byte or more left after the object: `third_party/serialize.py/conformance/end.txt` header, `docs/PACKET-WIRE-ALGORITHM.md` §3 END |
  | `4` | `value_out_of_range` | a decoded value, step or length above its declared range (read side): `third_party/serialize.py/conformance/compressed_float.txt` and `string.txt` |
  | `5` | `invalid_value` | a caller value the declaration does not admit (write side), and an unusable declaration or buffer: `docs/SPEC.md` §5.1, the writer table row 10 (recommended name `invalid_value` on write) |
  | `6` | `non_finite_float` | a NaN or an infinity: `docs/SPEC.md` §4.3, `docs/PACKET-WIRE-ALGORITHM.md` §2.4 and §3.3 `float32` rows |
  | `7` | `embedded_nul` | a `0x00` among a `string`'s used bytes: `third_party/serialize.py/conformance/string.txt` |
  | `8` | `invalid_utf8` | ill-formed UTF-8 in a `string`: `third_party/serialize.py/conformance/string.txt` |

  This slot uses only the codes named below; read side uses `value_out_of_range`, write side `invalid_value`.
- `is_string` is `1` for `string(max)` and `0` for `bytes(max)`.
- `p06_decode` treats `in[0..n)` as one whole packet holding the one field (no slack bytes past `n` are guaranteed; never read `in[n]` or beyond). In this order: fewer than `bitlen(max)` bits returns `1` (`past_end`); a length above `max` returns `4` (`value_out_of_range`); nonzero align padding returns `2` (`nonzero_padding`); a payload past the end returns `1` (`past_end`); for a string, a `0x00` among the used bytes returns `7` (`embedded_nul`), then ill-formed UTF-8 returns `8` (`invalid_utf8`); then END: any byte left after the payload returns `3` (`trailing_data`). On success it copies the used bytes to `payload[0..length)` (the driver passes `cap >= n + 1`, so a string may also write a terminator at `payload[length]`), sets `*len` to the length and `*bits` to the logical bit count (length bits + align padding + 8 * length; for example 32 for the string `abc` with `max` 15: 4 + 4 + 24).
- `p06_encode`, in this order: `len > max` returns `5` (`invalid_value`, `docs/SPEC.md` §5.1 row 4); for a string, a `0x00` returns `7` (`embedded_nul`), then ill-formed UTF-8 returns `8` (`invalid_utf8`) (§5.1 row 8); `cap` too small returns `5` (`invalid_value`). Otherwise it writes the length in `bitlen(max)` bits, zero align padding, then the bytes, and sets `*nout` to the byte count and `*bits` to the logical bit count (always `8 * *nout`).

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
