---
language: rust2
feature: packet arrays
slot: p07-packet-arrays
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-3b662300-0fe3-41bb-9fc6-616894ef4163
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 153a9e0aa0bb2a93b14b53560996071e488c3b49f028a063ec22238fe38b78fd
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p07-packet-arrays.go, internal/codegen/rust2/runtime/slot_p07-packet-arrays.rs, internal/codegen/rust2/slot_p07-packet-arrays_test.go, compiler/carries_rust2_p07-packet-arrays.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# rust2-p07-packet-arrays

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p07-packet-arrays.go` defines `func slotP07PacketArrays(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p07-packet-arrays")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p07-packet-arrays.rs` holds only `pub const SLOT: &str = "p07-packet-arrays";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`, so it cannot `use` the shared runtime's `BitWriter`/`BitReader`; write its own.
- `internal/codegen/rust2/slot_p07-packet-arrays_test.go` holds `TestSlot_Rust2_P07PacketArrays` and `TestSlot_Rust2_P07PacketArraysNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p07-packet-arrays.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Packet arrays are not a compiler carry construct, so leave it as it is.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint16` and array rows) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.1 (`bits_required`), §2.4 (the fixed and counted array rows) and §3 (`END`).

The field is an array of bare `uint16`. Two shapes:

- A fixed array `[N]uint16` has no count prefix: exactly N elements, each 16 raw bits, in order. The logical bit count is `16 * N`.
- A counted array `[Min..Max]uint16` carries the element count first: the count code `count - Min` in `bits_required(0, Max - Min)` bits (zero bits when `Min == Max`), then the elements with no intervening alignment. The logical bit count is `bits_required(0, Max - Min) + 16 * count`.

Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero. A read whose count code is above the declared span refuses before reading any element; it never clamps.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p07-packet-arrays.rs`, `std` only. Besides `SLOT`, `Reason` and the two trial functions below, give it its own small LSB-first bit writer and reader (`pub` names of your choice). Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow panics there: use checked arithmetic and never panic in any build — a broken write contract returns `Err`.
2. Test: `internal/codegen/rust2/slot_p07-packet-arrays_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p07-packet-arrays.rs"] mod slot;` and holds `#[test]` functions. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

The two tests are `TestSlot_Rust2_P07PacketArrays` and `TestSlot_Rust2_P07PacketArraysNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every element, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- Fixed: `encode fixed 4 4 1,2,3,4` returns `ok 64 0100020003000400`, and decoding that image returns `ok 64 1,2,3,4`.
- Counted: `encode counted 2 6 1,2` returns `ok 35 0800100000` (the zero count code in 3 bits, then the two elements), and decoding that image returns `ok 35 1,2`.
- An empty counted list with different lower bounds: `encode counted 2 6 -` is refused (below the minimum), while `encode counted 0 6 -` returns `ok 3 00`.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Rust2_P07PacketArrays` must also prove these refusals through the same codec:

- a spare count code: `decode counted 2 6 07` refuses as `value_out_of_range` before reading any elements;
- a fixed array with the wrong element count refuses as `invalid_value`: `encode fixed 4 4 1,2`;
- a counted array outside its bounds refuses as `invalid_value`: `encode counted 2 6 1` and seven elements for `counted 2 6`;
- an element outside `uint16` refuses as `invalid_value`: `encode fixed 1 1 65536` and a negative element (the Rust surface takes unsigned values, so prove the 65536 case plus a counted count above its maximum);
- a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`.

`TestSlot_Rust2_P07PacketArraysNegativeControl`: take the valid counted packet `0800100000` in memory, set its count code to 7 (byte `07` in place of `08`'s low bits, giving packet `0f00100000`'s count field), and require the read to refuse as `value_out_of_range`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `value_out_of_range` (a read count code beyond the declared span), `invalid_value` (a write-side count or element outside its domain), `past_end`, `nonzero_padding` and `trailing_data` (the packet-end rules of §3, in that stream order: the count check, the field read, then the end checks). The referee checks which Rust `Reason` variant the codec returned. Counted arrays whose bounds are equal still use the counted API. Their count field occupies zero bits, including when both bounds are zero.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE)

- The referee copies only `internal/codegen/rust2/runtime/slot_p07-packet-arrays.rs` next to its own `driver.rs`, which says `#[path = "slot_p07-packet-arrays.rs"] mod slot;` and calls the functions below. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose:
  - `pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue }` (exactly these five variants: the driver matches them exhaustively; derives are up to you)
  - `pub fn encode(counted: bool, min: u64, max: u64, values: &[u64]) -> Result<(Vec<u8>, u64), Reason>` — for a fixed array `counted` is false and `min == max` is its length; `Ok((bytes, bits))` with `bits` the logical bit count.
  - `pub fn decode(counted: bool, min: u64, max: u64, raw: &[u8]) -> Result<(Vec<u64>, u64), Reason>` — `Ok((values, bits))`.
- The referee's driver passes the request as a token line (tokens as argv and as a matching line on stdin): requests are five tokens, `encode|decode fixed|counted MIN MAX PAYLOAD`. For `encode`, PAYLOAD is the comma-separated decimal elements, or `-` for an empty list; for `decode`, PAYLOAD is the lowercase hex packet, or `-` for empty input. On success `encode` returns `ok BITS HEX` and `decode` returns `ok BITS VALUES` (the comma-separated unsigned decimal elements, or `-` for an empty list); a refusal returns `refuse <token>`.

Return exactly these replies and never panic: a panic, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the packet array codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
