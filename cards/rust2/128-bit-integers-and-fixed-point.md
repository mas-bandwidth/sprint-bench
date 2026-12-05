---
language: rust2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-34c6012a-e26c-4cb3-8243-fc30b0319a4e
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: e9db45ed96586b05180c59905ef638734819a805ee31e3670a89d3bc8de37d66
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p05-int128-fixed.go, internal/codegen/rust2/runtime/slot_p05-int128-fixed.rs, internal/codegen/rust2/slot_p05-int128-fixed_test.go, compiler/carries_rust2_p05-int128-fixed.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# rust2-p05-int128-fixed

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p05-int128-fixed.go` defines `func slotP05Int128Fixed(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p05-int128-fixed")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p05-int128-fixed.rs` holds only `pub const SLOT: &str = "p05-int128-fixed";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`, so it cannot `use` the shared runtime's `BitWriter`/`BitReader`; write its own.
- `internal/codegen/rust2/slot_p05-int128-fixed_test.go` holds `TestSlot_Rust2_P05Int128Fixed` and `TestSlot_Rust2_P05Int128FixedNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p05-int128-fixed.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. 128-bit and fixed-point values are not a compiler carry construct, so leave it as it is.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint128`, `int128`, `fixed(I,F)` and `ufixed(I,F)` rows), §4.6 (the equal-bound rule) and `docs/PACKET-WIRE-ALGORITHM.md` §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.1 (`bits_required`), §2.4 (`WRITE_SCALAR`) and §3 (`END`).

- A bare `uint128` is exactly 128 raw bits, little-endian: the value itself, no offset.
- A ranged `int128 | min = MIN, max = MAX` rides as the unsigned offset `value - MIN` in `bits_required(0, MAX - MIN)` bits: `bits_required` is the smallest bit count holding the span, and 0 bits when `MIN == MAX`. A read whose offset is above the span refuses; it never clamps.
- A `fixed(I,F)` or `ufixed(I,F)` field takes a raw scaled integer (the whole-unit value times `2^F`). With whole-unit bounds `MIN`/`MAX` the raw bounds are `MIN * 2^F` and `MAX * 2^F`, and the wire is the unsigned offset `raw - MIN * 2^F` in `bits_required(0, (MAX - MIN) * 2^F)` bits — the same ranged-offset encoding, at the scaled bounds. The declared storage width `I + F` bounds the declaration, not the wire width.
- Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p05-int128-fixed.rs`, `std` only. Besides `SLOT`, `Reason` and the eight trial functions below, give it its own small bit pack/unpack helpers (`pub` names of your choice). Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow and oversized shifts panic there: use checked arithmetic and never panic in any build — a broken write contract returns `Err`.
2. Test: `internal/codegen/rust2/slot_p05-int128-fixed_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p05-int128-fixed.rs"] mod slot;` and holds `#[test]` functions. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

The two tests are `TestSlot_Rust2_P05Int128Fixed` and `TestSlot_Rust2_P05Int128FixedNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Read every corpus file from the repository at test time; never hard-code fixture bytes in the runtime or the test.

- `third_party/serialize.py/conformance/int128.txt`, `uint128.txt` and `fixed.txt` (`docs/PACKET-WIRE-ALGORITHM.md` §6 row 4). Records are separated by blank lines; `#` lines are comments; each record has `operation` (`int128`, `uint128` or `fixed`), `name`, `param` lines (for `fixed`: `integer_bits`, `fraction_bits`, `min`, `max`), `bytes` (space-separated uppercase hex pairs, possibly empty), then `expect value = <integer>` (decimal, or `0x` hex with an optional leading minus) with `consumed <bits>` and possibly a `writer canonical` line, or `expect refused <reason>`. Run every record as one field at bit zero in a whole packet: an accepted record must decode to exactly that value and bit count and re-encode to the same bytes; a refused record must refuse with the record's own token (`value_out_of_range`, `past_end`).
- The `fixed` records' `min`/`max` are whole-unit bounds: `fixed(I,F)` with `min = -100, max = 100` has raw bounds `-100 * 2^F`/`100 * 2^F`.
- Worked example: `fixed` with `I = 8, F = 8, min = -100, max = 100` and raw value `-832` encodes to `ok 16 c060` and decodes back to `-832`.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Rust2_P05Int128Fixed` must also prove these refusals through the same codec:

- a read offset one above the span refuses as `value_out_of_range` (the `fixed.txt` record `fixed-q8-8-refuse-offset-one-past-the-raw-span` is one);
- a write outside its domain refuses as `invalid_value`: an `int128` value below `MIN` or above `MAX`, a `uint128` value of `2^128` or `-1` (the Rust surface takes `u128`, so prove the `int128` and fixed cases plus an int128 below its minimum), a scaled fixed raw outside its raw bounds;
- a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`.

`TestSlot_Rust2_P05Int128FixedNegativeControl`: take an accepted `fixed` record's packet in memory, add one to its offset (the first byte, for the Q8.8 worked example giving offset one past a value the reader accepts — use a record whose offset is below the span), and require the read to refuse or land on a different value than the unmodified packet, while the unmodified packet read the same way gives the record's value. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `value_out_of_range` (a read offset above its span), `invalid_value` (a write-side value outside its domain), `past_end`, `trailing_data` and `nonzero_padding` (in stream order: the field read first, so `past_end` and then `value_out_of_range` win over the end checks; then §3 `END`, which refuses a whole byte left after the field as `trailing_data` before it checks the final byte's unused bits for `nonzero_padding`). On the Rust surface these are the `Reason` variants of the same names.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE)

- The referee copies only `internal/codegen/rust2/runtime/slot_p05-int128-fixed.rs` next to its own `driver.rs`, which says `#[path = "slot_p05-int128-fixed.rs"] mod slot;` and calls the functions below. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose:
  - `pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue }` (exactly these five variants: the driver matches them exhaustively; derives are up to you)
  - `pub fn encode_uint128(value: u128) -> Result<(Vec<u8>, u64), Reason>` and `pub fn decode_uint128(raw: &[u8]) -> Result<(u128, u64), Reason>`
  - `pub fn encode_int128(min: i128, max: i128, value: i128) -> Result<(Vec<u8>, u64), Reason>` and `pub fn decode_int128(min: i128, max: i128, raw: &[u8]) -> Result<(i128, u64), Reason>`
  - `pub fn encode_fixed(integer_bits: u32, fraction_bits: u32, min: i128, max: i128, raw_value: i128) -> Result<(Vec<u8>, u64), Reason>` and `pub fn decode_fixed(integer_bits: u32, fraction_bits: u32, min: i128, max: i128, raw: &[u8]) -> Result<(i128, u64), Reason>`
  - `pub fn encode_ufixed(integer_bits: u32, fraction_bits: u32, min: u128, max: u128, raw_value: u128) -> Result<(Vec<u8>, u64), Reason>` and `pub fn decode_ufixed(integer_bits: u32, fraction_bits: u32, min: u128, max: u128, raw: &[u8]) -> Result<(u128, u64), Reason>`
  Each encode returns `Ok((bytes, bits))` and each decode `Ok((value, bits))`, with `bits` the field's logical bit count before terminal padding. The `integer_bits` argument bounds the declaration only and does not change the wire.
- The referee's driver passes the request as a token line (tokens as argv and as a matching line on stdin): `encode uint128 VALUE` / `decode uint128 HEX`; `encode int128 MIN MAX VALUE` / `decode int128 MIN MAX HEX`; `encode fixed I F MIN MAX RAW` / `decode fixed I F MIN MAX HEX`; `encode ufixed I F MIN MAX RAW` / `decode ufixed I F MIN MAX HEX`. `encode` returns `ok BITS HEX`; `decode` returns `ok BITS INTEGER`; a refusal returns `refuse <token>`. Numeric tokens are canonical base-10 integers; byte tokens are lowercase hex, or a single hyphen for empty input or output.

Return exactly these replies and never panic: a panic, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the 128-bit and fixed-point codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
