---
language: rust2
feature: ranged integers
slot: p03-ranged-int
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-987e6824-0ace-4cbf-a0b4-867bd71e9612
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p03-ranged-int.go, internal/codegen/rust2/runtime/slot_p03-ranged-int.rs, internal/codegen/rust2/slot_p03-ranged-int_test.go, compiler/carries_rust2_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P03RangedInt(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P03RangedInt(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p03-ranged-int surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# p03-ranged-int — Ranged integers

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p03-ranged-int.go` defines `func slotP03RangedInt(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p03-ranged-int")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p03-ranged-int.rs` holds only `pub const SLOT: &str = "p03-ranged-int";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. This file is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/rust2/slot_p03-ranged-int_test.go` holds `TestSlot_Rust2_P03RangedInt` and `TestSlot_Rust2_P03RangedIntNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p03-ranged-int.go` is an empty `package compiler` file. A plain ranged integer is not a compiler carry construct, so leave it empty (a comment is fine).

## THE STANDARD

Read `docs/PORT-RUST2.md`, docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §2.1 (`bits_required`), §2.4 (`PUT_RANGED`), §3.2 (`GET_RANGED`) and §6 (the byte oracle).

- bits_required = 0 iff min==max else bitlen(max-min), computed as `64 - ((hi as u64).wrapping_sub(lo as u64)).leading_zeros()`.
- Write offset = `(value as u64).wrapping_sub(lo as u64)`, LSB-first, low 32-bit group first.
- Read refuses iff offset > `(hi as u64).wrapping_sub(lo as u64)`. Reject, never clamp.
- Stay in the unsigned domain end to end (ranges crossing zero, spans above 2^31 and above 2^63). A degenerate range uses zero bits.

Never hardcode fixture bytes: the test reads them from `testdata/`.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p03-ranged-int.rs`, `std` only. Besides `SLOT` and the two trial functions below, give it a small LSB-first bit writer and reader with `PUT_RANGED`/`GET_RANGED` (your own `pub` names), so the test can stream several ranged fields through one buffer. Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle).
2. Test: `internal/codegen/rust2/slot_p03-ranged-int_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p03-ranged-int.rs"] mod slot;` and holds `#[test]` functions. Copy fixture files into `dir` (`repoRoot(t)` gives the repository root) and load them with `include_bytes!`/`include_str!`, as `TestFoundationOracle` does. Keep `t.Parallel()`, and use no network.

Positive vectors:
`testdata/wire/bench_ints.bin` (14 bytes; `testdata/wire/bench_ints.bits` holds `110`) is one packet of ten ranged `int32` fields, written in this order with these ranges (its schema file is not in this tree, and this card does not generate code from a schema: the vectors exercise the slot's runtime codec directly):

| field | min | max | bits | value in the golden |
|---|---|---|---|---|
| f0 | -100 | 100 | 8 | -37 |
| f1 | 0 | 65535 | 16 | 12345 |
| f2 | -1000000 | 1000000 | 21 | 987654 |
| f3 | 0 | 3 | 2 | 2 |
| f4 | -15 | 15 | 5 | -15 |
| f5 | 0 | 1000 | 10 | 777 |
| f6 | -2048 | 2047 | 12 | -2048 |
| f7 | 0 | 255 | 8 | 200 |
| f8 | -600000 | 600000 | 21 | -543210 |
| f9 | 0 | 100 | 7 | 99 |

Reading the golden field by field with those ranges (LSB-first, declaration order) must give exactly those ten values, consume 110 bits and pass the packet end (the last byte carries two zero padding bits); writing the ten values must reproduce the 14 bytes exactly. Assert every field value, the bit count and the bytes; a test that only copies bytes proves nothing. Read the `.bin` and `.bits` files from the repository at test time (the test may hand their bytes to the code under test); do not hard-code them in the implementation.

`examples/Types.schema` and `examples/Degenerate.schema` are not vectors for this card: they need constructs owned by slots that have not landed at this base, and `Degenerate.schema` declares no ranged field.
- Decode the golden field by field through `GET_RANGED` and check each value and the 110-bit count (from the `.bits` file), then re-encode through `PUT_RANGED` and compare the bytes. Add single-field round trips through `encode`/`decode` for a shifted signed range, a zero-crossing span above 2^31, the full `i64` range (64 bits), and a singleton (0 bits, empty `Vec`).

Refusals (each `Err(())`, never clamp): an all-ones offset above the span (for example `[0,5]` takes 3 bits, so offset 6 or 7 refuses); nonzero padding bits in the final byte; a slice one byte short or one byte long; a non-empty slice for a singleton; `encode` of a value below `lo` or above `hi`.

NegativeControl: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (field `f0` then carries offset 255, above its span of 200), compile against the copy, and require the `f0` read to refuse. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee copies only `internal/codegen/rust2/runtime/slot_p03-ranged-int.rs` next to its own `driver.rs`, which says `#[path = "slot_p03-ranged-int.rs"] mod slot;` and calls `slot::decode` and `slot::encode`. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only). The module must expose:
  - `pub fn encode(lo: i64, hi: i64, value: i64) -> Result<(Vec<u8>, u32), ()>`
  - `pub fn decode(lo: i64, hi: i64, raw: &[u8]) -> Result<(i64, u32), ()>`
- `Ok((bytes, bits))` / `Ok((value, bits))` returns the LSB-first encoded bytes or the decoded integer, plus the bit width (`0` bits and an empty `Vec` when `lo == hi`). `Err(())` is reported as `"range"` on `encode` (`hi < lo`, `value < lo` or `value > hi`) and as `"wire"` on `decode` (`hi < lo`, `raw.len() != ((bits + 7) / 8) as usize`, nonzero unused high bits, or unsigned `offset > (hi as u64).wrapping_sub(lo as u64)`). Never clamp.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
