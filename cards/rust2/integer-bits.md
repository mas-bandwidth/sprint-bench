---
language: rust2
feature: integer bits
slot: p02-int-bits
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 4720f652fe89d8e92f398fced3082d5bd6d849303d3eea94e6483bbba4888b3d
canary: sprint-cards-b81810b7-4466-4cda-b85f-a5d469f77504
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p02-int-bits.go, internal/codegen/rust2/runtime/slot_p02-int-bits.rs, internal/codegen/rust2/slot_p02-int-bits_test.go, compiler/carries_rust2_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P02IntBits(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P02IntBits(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p02-int-bits surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# p02-int-bits — Integer bits

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p02-int-bits.go` defines `func slotP02IntBits(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p02-int-bits")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p02-int-bits.rs` holds only `pub const SLOT: &str = "p02-int-bits";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`, so it cannot `use` the shared runtime's `BitWriter`/`BitReader`; write its own.
- `internal/codegen/rust2/slot_p02-int-bits_test.go` holds `TestSlot_Rust2_P02IntBits` and `TestSlot_Rust2_P02IntBitsNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p02-int-bits.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Raw bits are not a compiler carry construct, so leave it as it is.

## THE STANDARD

Read `docs/PORT-RUST2.md`, docs/SPEC.md §4.3 and §4.6, and docs/PACKET-WIRE-ALGORITHM.md §0 (bit order), §1.1 (`PUT_BITS`/`GET_BITS`, width `[1, 32]`), §1.4 (`PUT_VALUE`/`GET_VALUE`, a width above 32 goes low 32 bits first, then the high `n - 32` bits), §2.4 (`bits(N)`, bare `intN`/`uintN`, `bool`), §3 (the `END` procedure), and §6 (the byte oracle).

- Bit `i` of the stream is bit `i % 8` of byte `i / 8` (LSB-first). Fields are packed back to back in declaration order with no padding between them.
- `bits(N)`, N in `[1, 64]`: `PUT_VALUE(value, N)`. A bare `uintN` is N raw bits. A bare signed `intN` is cast to the same-width unsigned first (`-1` as `int8` is `0xff` in 8 bits, never a sign-extended 64-bit pattern), and a read casts the N bits back as two's complement. `bool` is one bit.
- Read: a field that runs past the end of the data refuses (check `bits_read + n <= 8 * len` first). After the last field, `END` refuses a whole unread byte and refuses nonzero unused bits in the final byte. The logical bit count is the sum of the widths; the packet is `(bits + 7) / 8` bytes.
- Write: a value that does not fit its declared width is refused, never truncated.
- Refusal names: docs/PACKET-WIRE-ALGORITHM.md and docs/SPEC.md §5.1 say only REFUSE / "refused" for these cases; the referee scores the conformance corpus's tokens, spelled in `third_party/serialize.py/conformance/*.txt`: `past_end` (a read past the end of the data; `third_party/serialize.py/conformance/bits.txt:154`), `nonzero_padding` (a set bit among the final byte's unused bits; `third_party/serialize.py/conformance/end.txt:66`) and `trailing_data` (a whole byte or more left after the object; `third_party/serialize.py/conformance/end.txt:39`) on read. On write, a value wider than its width (SPEC §5.1 row 2, which names no token) is `invalid_value`: SPEC §5.1 row 10's recommended write-side name for an off-range float, which this card's contract also uses for an off-width `bits` value; the spec does not name it for bits widths.

Never hardcode fixture bytes: the test reads them from `testdata/`.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p02-int-bits.rs`, `std` only. Besides `SLOT` and the two trial functions below, give it a small LSB-first bit writer and reader with `PUT_VALUE`/`GET_VALUE` for widths 1..=64 (your own `pub` names), and helpers that cast a signed value to its same-width unsigned pattern and back (your own `pub` names). Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow and a shift by 64 or more panic there: mask with care for width 64.
2. Test: `internal/codegen/rust2/slot_p02-int-bits_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p02-int-bits.rs"] mod slot;` and holds `#[test]` functions. Copy the fixture files you use (`probebits.bin`, `probebits.bits`, `bench_bits.bin` and `bench_bits.bits`) into `dir` (`repoRoot(t)` gives the repository root) and load them with `include_bytes!`/`include_str!`, as `TestFoundationOracle` does. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

Positive vectors (decode, assert every field value and the bit count read from the `.bits` file, then encode the same values and require the identical bytes):
- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the golden of `ProbeBits` in `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, then `sensor uint32 | min = 0, max = 4294967295` and `nonce uint64 | min = 0, max = 18446744073709551615`. Those two ranged fields span their whole storage type, so on the wire they are exactly 32 and 64 raw bits. Read as widths 9, 33, 64, 32, 64 it gives small=511, boundary=8589934591, wide=18364758544493064720, sensor=4294967295, nonce=18446744073709551615.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }`, packed LSB-first in declaration order. Decoding it gives exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164.
- Signed and bool round trips through your own helpers and the stream (no fixture): `int8` -1 is the 8-bit pattern `0xff`; `int16` -2 is `0xfffe`; `int32` -2147483648 is `0x80000000`; `int64` -1 is 64 one bits; each reads back to the same signed value. A `bool` true then false is two bits, `[0x01]`.

Refusals: `Refusal::PastEnd` for `probebits` with its last byte removed (the stream ends mid-field); `Refusal::TrailingData` for `probebits` with one extra `0x00` byte appended; `Refusal::NonzeroPadding` for `probebits` with bit `0x04` set in its final byte (202 bits use only the low 2 bits of byte 25, so that is an unused bit); `Err(())` from `encode` of 512 in a 9-bit field, of 8589934592 in a 33-bit field, and with a width of 0 or 65.

NegativeControl: copy `probebits.bin` into `t.TempDir()` with its last byte removed, compile against that copy in its own `rust2run` call (its own `t.TempDir()` and entry, whose `#[test]` loads the copy with `include_bytes!` and asserts the refusal, so the Rust binary fails if the read accepts), and require the decode with widths 9, 33, 64, 32, 64 to refuse as `Refusal::PastEnd`. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The spec makes Rust's write-side value checks debug assertions; this card's trial functions instead return `Err` for a broken write contract in every build, and never panic.
- The referee copies only `internal/codegen/rust2/runtime/slot_p02-int-bits.rs` next to its own `driver.rs`, which says `#[path = "slot_p02-int-bits.rs"] mod slot;` and calls `slot::decode` and `slot::encode`. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose:
  - `pub enum Refusal { PastEnd, NonzeroPadding, TrailingData }` (exactly these three variants: the driver matches them exhaustively; derives are up to you)
  - `pub fn decode(widths: &[u32], raw: &[u8]) -> Result<(Vec<u64>, u64), Refusal>`
  - `pub fn encode(widths: &[u32], values: &[u64]) -> Result<(Vec<u8>, u64), ()>`
- `widths` are the field widths in declaration order, each read or written as `GET_VALUE`/`PUT_VALUE` of that many bits, LSB-first, a width above 32 low 32 bits first. `decode` returns `Ok((values, bits))`: one unsigned value per width, in order, and the total bit count. `encode` returns `Ok((bytes, bits))`: `(bits + 7) / 8` bytes with zero padding bits, and the total bit count.
- The driver reports each refusal by its spec token:

  | result | token |
  |---|---|
  | `decode` `Err(Refusal::PastEnd)`: the data ends inside a field | `past_end` |
  | `decode` `Err(Refusal::NonzeroPadding)`: a set unused bit in the final byte | `nonzero_padding` |
  | `decode` `Err(Refusal::TrailingData)`: a whole byte left after the last field | `trailing_data` |
  | `encode` `Err(())`: a width outside 1..=64, `values.len() != widths.len()`, or a value that does not fit its width | `invalid_value` |

  The trial only passes widths in 1..=64 to `decode`; for any other width `decode` must return some `Err` and never panic. Never truncate or clamp.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are within the four in PATHS (the carry file may stay unchanged).
