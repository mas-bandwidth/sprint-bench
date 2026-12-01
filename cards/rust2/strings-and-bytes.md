---
language: rust2
feature: strings and bytes
slot: p06-strings-bytes
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-db29af30-0b54-4cdf-a719-6fdbbf6c8b30
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p06-strings-bytes.go, internal/codegen/rust2/runtime/slot_p06-strings-bytes.rs, internal/codegen/rust2/slot_p06-strings-bytes_test.go, compiler/carries_rust2_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# p06-strings-bytes — Strings and byte blocks

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p06-strings-bytes.go` defines `func slotP06StringsBytes(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p06-strings-bytes")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p06-strings-bytes.rs` holds only `pub const SLOT: &str = "p06-strings-bytes";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`, so it cannot `use` the shared runtime's `BitWriter`/`BitReader`, `check_utf8` or `check_string`; write its own.
- `internal/codegen/rust2/slot_p06-strings-bytes_test.go` holds `TestSlot_Rust2_P06StringsBytes` and `TestSlot_Rust2_P06StringsBytesNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p06-strings-bytes.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Strings and bytes are not a compiler carry construct, so leave it as it is.

## THE STANDARD

Read `docs/PORT-RUST2.md`, docs/SPEC.md §4.3, §4.7 and §5, and docs/PACKET-WIRE-ALGORITHM.md §0 (bit order), §1.2 (`ALIGN`), §1.3 (`PUT_BYTES`/`GET_BYTES`), §2.1 (`bits_required`), §2.4 (`PUT_RANGED` and the `string(N)`/`bytes(N)` row), §3 (the `END` procedure), §3.2 (`GET_RANGED`), §3.3 (the `bytes(N)`/`string(N)` rows), §3.6 (string content) and §6.

- `string(N)`/`bytes(N)` ride as the length, a ranged integer over `[0, N]` in `bits_required(0, N)` = `32 - N.leading_zeros()` bits (LSB-first), then an align to the next byte boundary (zero bits; none when already aligned; length 0 still aligns), then the used bytes. Nothing past the used length is written.
- Read: a length above `N` refuses before any payload is read. Nonzero alignment padding, data ending inside the field, a whole byte left after the field, or nonzero unused bits in the final byte refuse. For `string` only, after the payload is read: any `0x00` in the used bytes refuses (`embedded_nul`), then ill-formed UTF-8 under Unicode Table 3-7 refuses (`invalid_utf8`: overlong forms, UTF-16 surrogates encoded in UTF-8, code points above U+10FFFF, truncated sequences, bare continuation bytes, `0xFE`/`0xFF`; Rust's `std::str::from_utf8` implements exactly this). `bytes` has neither content check.
- Write: a payload longer than `N` refuses; a `string` payload with a `0x00` or ill-formed UTF-8 refuses, the zero byte checked first.
- Refusal names: docs/PACKET-WIRE-ALGORITHM.md and docs/SPEC.md §5.1 say only REFUSE / "refused" for these cases; the referee scores the conformance corpus's tokens, spelled in `third_party/serialize.py/conformance/*.txt`: `past_end` (a read past the end of the data; `third_party/serialize.py/conformance/bits.txt:154`), `nonzero_padding` (a set bit among the final byte's unused bits or in the align padding; `third_party/serialize.py/conformance/end.txt:66`, `third_party/serialize.py/conformance/align.txt:86`) and `trailing_data` (a whole byte or more left after the object; `third_party/serialize.py/conformance/end.txt:39`); on read, a length above `N` is `value_out_of_range` (`third_party/serialize.py/conformance/string.txt:121`); a zero byte in a `string`'s used bytes is `embedded_nul` (`third_party/serialize.py/conformance/string.txt:167`) and ill-formed text is `invalid_utf8` (`third_party/serialize.py/conformance/string.txt:212`). On write, a payload longer than `N` (SPEC §5.1 row 4, which names no token) is `invalid_value`: SPEC §5.1 row 10's recommended write-side name for an off-range float, which this card's contract also uses for an over-long payload; the spec does not name it for string lengths.

Never hardcode fixture bytes: the test reads them from `testdata/`.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p06-strings-bytes.rs`, `std` only. Besides `SLOT`, `Reason` and the two trial functions below, give it a small LSB-first bit writer and reader with ranged-length, align and byte-payload operations (your own `pub` names). Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow and a shift by 64 or more panic there.
2. Test: `internal/codegen/rust2/slot_p06-strings-bytes_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p06-strings-bytes.rs"] mod slot;` and holds `#[test]` functions. Copy the fixture files you use (`chat.bin` and `chat.bits`) into `dir` (`repoRoot(t)` gives the repository root) and load them with `include_bytes!`/`include_str!`, as `TestFoundationOracle` does. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

Positive vectors (decode, assert the payload and the bit count, then encode the payload and require the identical bytes):
- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the golden of `Chat` in `examples/Wire.schema`: `text string(MaxChatLength)`, where `examples/Constants.schema` declares `const MaxChatLength = 256`. So the length is 9 bits (value 11), then 7 zero padding bits, then the 11 bytes `wire parity`. `decode(true, 256, ..)` gives that payload and 104 bits.
- `decode(true, 15, &[0x06, 0x67, 0x6f, 0x6c, 0x64, 0x65, 0x6e])` is `Ok((b"golden".to_vec(), 56))` (4-bit length, 4 bits of padding); `decode(true, 15, &[0x00])` is the empty string with 8 bits (the align still happens).
- `bytes`: `encode(false, 4, &[0x00, 0xff])` is `Ok((vec![0x02, 0x00, 0xff], 24))` (3-bit length); `encode(false, 255, &[0x00])` is `Ok((vec![0x01, 0x00], 16))`; `decode(false, 15, &[0x03, 0x00, 0xc0, 0xaf])` accepts (`bytes` has no text checks).

Refusals: `Reason::ValueOutOfRange` for `decode(true, 10, &[0x0b])`; `Reason::InvalidValue` for `encode(true, 10, b"hello world")`. `Reason::EmbeddedNul` for `decode(true, 15, &[0x03, 0x61, 0x00, 0x62])` and `encode(true, 15, &[0x61, 0x00, 0x62])`. `Reason::InvalidUtf8` at `string(15)` for each payload `c1 bf` (overlong), `e0 80 af` (overlong), `ed b0 80` (surrogate U+DC00), `f4 90 80 80` (above U+10FFFF), `fe`, `80` (bare continuation) and `e2 82` (truncated), both on `decode` (with the length byte in front) and on `encode`. For the `golden` packet above: `Reason::NonzeroPadding` with its first byte `0x16` (a set align padding bit), `Reason::PastEnd` with its last byte removed, and `Reason::TrailingData` with an extra `0x00` byte appended.

NegativeControl: copy `chat.bin` into `t.TempDir()`, set its byte 6 (a used payload byte) to `0x00`, compile against that copy in its own `rust2run` call (its own `t.TempDir()` and entry, whose `#[test]` loads the copy with `include_bytes!` and asserts the refusal, so the Rust binary fails if the read accepts), and require `decode(true, 256, ..)` to refuse as `Reason::EmbeddedNul`.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The spec makes Rust's write-side checks debug assertions; this card's trial functions instead return `Err` for a broken write contract in every build, and never panic.
- The referee copies only `internal/codegen/rust2/runtime/slot_p06-strings-bytes.rs` next to its own `driver.rs`, which says `#[path = "slot_p06-strings-bytes.rs"] mod slot;` and calls `slot::decode` and `slot::encode`. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose exactly:
  - `pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue, EmbeddedNul, InvalidUtf8 }` (exactly these seven variants: the driver matches them exhaustively; derives are up to you)
  - `pub fn decode(text: bool, max: u32, raw: &[u8]) -> Result<(Vec<u8>, u64), Reason>`
  - `pub fn encode(text: bool, max: u32, payload: &[u8]) -> Result<(Vec<u8>, u64), Reason>`
- Each call is one packet holding one field: `string(max)` when `text` is true, `bytes(max)` when false. `decode` returns the used payload bytes and the logical bit count (length bits, padding and payload; 8 times the packet length on success). `encode` returns the packet bytes and the same bit count. Check order on `decode`: read the length (`PastEnd` if the data ends), `ValueOutOfRange` if above `max`, the align padding (`PastEnd` if the data ends, `NonzeroPadding` if a bit is set), the payload (`PastEnd` if the data ends), then for a string `EmbeddedNul` then `InvalidUtf8`, then `END` (`NonzeroPadding`, `TrailingData`). On `encode`: `InvalidValue` for a payload longer than `max`, then for a string `EmbeddedNul` then `InvalidUtf8`.
- The driver reports each variant by its spec token:

  | variant | token |
  |---|---|
  | `Reason::PastEnd` | `past_end` |
  | `Reason::NonzeroPadding` | `nonzero_padding` |
  | `Reason::TrailingData` | `trailing_data` |
  | `Reason::ValueOutOfRange` | `value_out_of_range` (read side) |
  | `Reason::InvalidValue` | `invalid_value` (write side) |
  | `Reason::EmbeddedNul` | `embedded_nul` |
  | `Reason::InvalidUtf8` | `invalid_utf8` |

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are within the four in PATHS (the carry file may stay unchanged).
