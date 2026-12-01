---
language: c2
feature: strings and bytes
slot: p06-strings-bytes
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-bb329fa5-cbda-4490-b680-bb576fc45df8
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p06-strings-bytes.go, internal/codegen/c2/runtime/slot_p06-strings-bytes.h, internal/codegen/c2/slot_p06-strings-bytes_test.go, compiler/carries_c2_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit c8552ba62114ae951e3d9f789f5c688995c6f3bc, the clean-room C11 target `c2` under `//go:build schema_leg_c2`, package `internal/codegen/c2`. The slot's four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/c2/slot_p06-strings-bytes.go` registers `registerSlot("p06-strings-bytes", func() error { return unimplementedSlot("p06-strings-bytes") })`. A slot hook is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. `Generate` in `c2.go` (a shared file, not in PATHS) refuses every `string(N)`/`bytes(N)` field (`scalarOf` has no case for them); this card does not change that. Make the hook return `nil`; nothing else in this file is required.
- `internal/codegen/c2/runtime/slot_p06-strings-bytes.h` is an empty include-guarded header (guard `C2_SLOT_P06_STRINGS_BYTES_H`). It is embedded and emitted beside every unit, and every emitted unit header `#include`s it after `c2_runtime.h` and the other slot headers. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/c2/slot_p06-strings-bytes_test.go` holds `TestSlot_C2_P06StringsBytes` and `TestSlot_C2_P06StringsBytesNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_c2_p06-strings-bytes.go` is an empty `package compiler` file. Packet strings are not a compiler carry construct (the carry keys are table constructs), so leave it empty (a comment is fine).

## THE STANDARD

Read `docs/PORT-C2.md` ("THE WIRE CONTRACT", "THE RUNTIME", "THE SLOTS", "THE HARNESS"), docs/SPEC.md §4.3 and §5 (the write contract), and docs/PACKET-WIRE-ALGORITHM.md §1.2 (ALIGN), §1.3 (BYTES), §2.1 (bits_required), §2.4 (WRITE_SCALAR, the `string(N)`/`bytes(N)` row), §3 (the reader and `END`), §3.2 (GET_RANGED), §3.3 (READ_FIELD/READ_SCALAR), §3.6 (string(N) content) and §6 (the byte oracle). Read expected bytes and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- string(N)/bytes(N): PUT_RANGED(length,0,N) then PUT_BYTES with ALIGN inside the primitive; length 0 still aligns. The length prefix is `bits_required(0, N)` bits (string(15) is 4 bits, string(256) is 9 bits), then zero bits up to the next byte boundary, then the used bytes.
- Read: length outside [0,N] refuses (`value_out_of_range`); string then interior-0x00 check (`embedded_nul`), then UTF-8 Table 3-7 (overlongs, surrogates, >10FFFF, 0xFE/0xFF refuse; `invalid_utf8`). bytes: neither check.
- The order of read refusals: exhaustion in the prefix (`past_end`), length above N (`value_out_of_range`), nonzero align padding (`nonzero_padding`), payload past the end (`past_end`), then (string only) interior null (`embedded_nul`), then UTF-8 (`invalid_utf8`), and only then `END` (a whole byte left over is `trailing_data`).
- Write: length above N refuses first (`invalid_value`, docs/SPEC.md §5.1 rows 4 and 10); then, for `string` only, interior null (`embedded_nul`), then UTF-8 (`invalid_utf8`) (SPEC.md §5.1 row 8). In this card every write-side check is a refusal return in every build (not an `assert`).
- Tail past used length never rewritten.

## THE TASK

1. Runtime: `internal/codegen/c2/runtime/slot_p06-strings-bytes.h`. Use only `<stdint.h>`, `<stddef.h>` and `<string.h>`, never `c2_runtime.h` (its `c2_utf8_valid` lives in `c2_runtime.c`, which the trial driver does not compile), because the trial driver compiles this header alone. Write your own UTF-8 Table 3-7 validator. It must compile clean under `cc -std=c11 -O1 -Wall -Werror`. Define every function `static inline`. The header lands in two translation units of every emitted program (`<unit>.c` and the test's `main.c`), so a non-static definition is a duplicate symbol at link time and breaks `TestFoundationOracle`. `static inline` is also not an unused-function warning. A later plain prototype `int p06_decode(...);` (the trial driver's) refers to the same internal function (C11 §6.2.2), which is valid. Prefix every name (functions, types, macros) with `p06_` / `P06_`: the header shares every emitted translation unit with `c2_runtime.h` and the other slot headers. Provide `p06_decode` and `p06_encode` with the exact signatures and return codes in the trial contract below (internal helpers are your own).
2. Test: `internal/codegen/c2/slot_p06-strings-bytes_test.go`. Use the package's `c2run(t, files, main)` from `foundation_test.go`. It writes `files` and `main.c` to a `t.TempDir()`, compiles every `.c` with `cc -std=c11 -O1 -Wall -Werror -I <dir>`, runs the binary with a 60-second timeout, and returns stdout and an error. Take the header from the package's `runtimeStub("p06-strings-bytes")` (the embedded copy), put it in `files["slot_p06-strings-bytes.h"]`, and write a C `main` that includes it. Use `readFixture(t, "chat.bin")` (it reads `testdata/wire/<name>`) and `cArray(name, data)` from `foundation_test.go` (it returns a `static const uint8_t name[len] = {...};` definition) to hand fixture bytes to C; read the `.bits` file the same way and parse the decimal. Assert what the program prints. Keep `t.Parallel()` and the build tag line `//go:build schema_leg_c2` at the top, and use no network or real time beyond `c2run`'s timeout.

Positive vectors:

- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the `Chat` type in `examples/Wire.schema`: `text string(MaxChatLength)`, with `MaxChatLength = 256` declared in `examples/Constants.schema`. So the packet is a 9-bit length (11), 7 zero align bits, then the 11 used bytes `wire parity`. Decode it as `string` with max 256, check the length, the text, and the 104-bit count, then encode the text back: the bytes must equal the file.
- An empty `string` with max 300 encodes to 2 zero bytes (9-bit length 0, 7 align bits) and 16 bits, and decodes back to length 0.
- `string` with max 15 accepts well-formed multibyte UTF-8: C3 A9 (U+00E9), E2 82 AC (U+20AC), F4 8F BF BF (U+10FFFF), each round-tripping through encode and decode (one length byte then the payload).
- `bytes` with max 3 accepts the payload 00 FE 00 (no text checks): wire 03 00 FE 00, 32 bits.
- The classic serialize corpora are at `third_party/serialize.py/conformance/` (`string.txt`, `bytes.txt`, among others). They are optional extra vectors: `STANDARD.md`, which their headers cite, is not in this tree, but each file's header comments describe its records (blank-line separated `operation`, `name`, `param`, `bytes`, `expect value|bits|refused <token>`, `consumed`, `writer` lines), and they are where the refusal tokens below are spelled. In `string.txt`, `param buffer_size = B` is a `string(B-1)` (the length range is [0, B-1]).
- There is no `bytes(N)` golden (`Block` in `examples/Wire.schema` has no fixture). This card does not generate code from a schema: the vectors exercise the slot's runtime codec directly.

Refusals (each must refuse with its code from the table in the trial contract, never clamp; decode the packet `<length byte> <payload>` as `string` with max 15 unless stated):
- interior 0x00 in used bytes: 61 00 62 (`embedded_nul`, code 7, on decode and on encode);
- UTF-8 (`invalid_utf8`, code 8, on decode and on encode): C0 AF (overlong), E0 80 AF (overlong), F0 80 80 AF (overlong), ED B0 80 (encoded surrogate), F4 90 80 80 (above U+10FFFF), E2 82 (truncated), C2 (truncated), 80 (bare continuation), FE, FF, F8 88 80 80 80 (five-byte form);
- the same bytes as `bytes` accept;
- length one above N: chat with its 9-bit length set to 257 (`value_out_of_range`, code 4), and encoding 257 bytes as `string` with max 256 (`invalid_value`, code 5);
- chat with a nonzero align padding bit (bit 1 of byte 1; `nonzero_padding`, code 2), chat truncated by one byte (`past_end`, code 1), and chat with one extra trailing byte (`trailing_data`, code 3).

NegativeControl: copy `chat.bin` into `t.TempDir()`, set the first used text byte (byte 2) of the copy to 0x00, write it, read it back in, and require `p06_decode` as `string` with max 256 to refuse with `embedded_nul` (code 7). The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee copies only `internal/codegen/c2/runtime/slot_p06-strings-bytes.h` next to its own `driver.c`, which `#include "slot_p06-strings-bytes.h"` and then declares the two prototypes below. It builds with `cc -std=c11 -O1 -Wall -Werror -o driver driver.c` and runs one request per process. The header must provide:
  - `int p06_decode(int is_string, uint32_t max, const unsigned char *in, size_t n, unsigned char *payload, size_t cap, size_t *len, int *bits);`
  - `int p06_encode(int is_string, uint32_t max, const unsigned char *payload, size_t len, unsigned char *out, size_t cap, size_t *nout, int *bits);`
- `is_string` is 1 for `string(max)` and 0 for `bytes(max)`; `max` is N, in [1, 65535].
- Return codes. Every refusal is one code, and each code is exactly one refusal token of the specification. The driver prints `refuse <token>` for the code; any other nonzero code fails the case.

| code | token | the refusal | where BASE names the token |
|---|---|---|---|
| 0 | (none) | success | |
| 1 | `past_end` | a read past the packet end (exhaustion mid-field) | docs/PACKET-WIRE-ALGORITHM.md §1.1 `GET_BITS`; `expect refused past_end` in third_party/serialize.py/conformance/bits.txt |
| 2 | `nonzero_padding` | nonzero align padding, or nonzero unused bits in the final byte | PACKET-WIRE-ALGORITHM §1.2 `ALIGN_READ` and §3 `END`; third_party/serialize.py/conformance/align.txt |
| 3 | `trailing_data` | a whole byte or more left after the object | PACKET-WIRE-ALGORITHM §3 `END`; third_party/serialize.py/conformance/end.txt |
| 4 | `value_out_of_range` | read side: a decoded value, length or step above its declared range | PACKET-WIRE-ALGORITHM §3.2 and §3.4; third_party/serialize.py/conformance/compressed_float.txt and string.txt |
| 5 | `invalid_value` | write side: a value, length or step the declaration does not admit (also a bad parameter or a `cap` too small, which the referee never sends) | docs/SPEC.md §5.1 table, row 10 ("recommended name `invalid_value` on write") |
| 6 | `non_finite_float` | a NaN or an infinity, on read or write | PACKET-WIRE-ALGORITHM §2.4 and §3.3 float rows; third_party/serialize.py/conformance/float.txt |
| 7 | `embedded_nul` | a 0x00 among the used bytes of a `string` | PACKET-WIRE-ALGORITHM §3.6; third_party/serialize.py/conformance/string.txt |
| 8 | `invalid_utf8` | ill-formed UTF-8 in a `string` (Unicode Table 3-7) | PACKET-WIRE-ALGORITHM §3.6; third_party/serialize.py/conformance/string.txt |

  This card uses read-side `value_out_of_range` and write-side `invalid_value` for an off-range value.
- Codes 7 and 8 apply only when `is_string`; code 6 never applies to this slot.
- `p06_decode` reads the packet `in[0..n)` (exactly `n` bytes, no slack) in the refusal order above (a `cap` below `length` is 5), copies the used bytes into `payload[0..length)` (`cap` is at least `max + 1`, so a C terminator at `payload[length]` is allowed), and sets `*len = length` and `*bits` = the logical bit count at the end of the field (prefix bits + align bits + 8 * length).
- `p06_encode` refuses `len > max` (5), then for a string interior null (7) then UTF-8 (8), then a `cap` too small (5); it writes the length prefix, zero align bits and the payload, and sets `*nout` (whole bytes) and `*bits` (the same logical count, always `8 * *nout` here).

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
