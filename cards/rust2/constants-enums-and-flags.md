---
language: rust2
feature: constants enums and flags
slot: p01-const-enum-flags
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: ecc8f9f9d9dd5d203fdd788f5e6f2abcb2c6ef450857ecc7d6843f13d4af3bac
canary: sprint-cards-c396ae42-0aff-4821-9dd0-7ba3c52251ca
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p01-const-enum-flags.go, internal/codegen/rust2/runtime/slot_p01-const-enum-flags.rs, internal/codegen/rust2/slot_p01-const-enum-flags_test.go, compiler/carries_rust2_p01-const-enum-flags.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# rust2-p01-const-enum-flags

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p01-const-enum-flags.go` defines `func slotP01ConstEnumFlags(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p01-const-enum-flags")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p01-const-enum-flags.rs` holds only `pub const SLOT: &str = "p01-const-enum-flags";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`, so it cannot `use` the shared runtime's `BitWriter`/`BitReader`; write its own.
- `internal/codegen/rust2/slot_p01-const-enum-flags_test.go` holds `TestSlot_Rust2_P01ConstEnumFlags` and `TestSlot_Rust2_P01ConstEnumFlagsNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p01-const-enum-flags.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Constants, enums and flags are not a compiler carry construct, so leave it as it is.

## THE STANDARD

The wire for this slot is `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.2 and §3.1 (`WRITE_ITEM`/`READ_ITEM`: the constant and reserved rows), §2.4 and §3.3 (`WRITE_SCALAR`/`READ_SCALAR`: the enum and flags rows) and §3 (`END`); packet-end rules are `docs/SPEC-CONFORMANCE.md` under "Packet end and the logical bit count".

The declaration is a single 13-bit packet, fields in declaration order, LSB-first with no padding between fields:

| field | width | wire rule |
|---|---|---|
| constant | 3 bits | always the value 5 |
| reserved | 2 bits | always zero; a reader refuses a set bit |
| `state` enum | 3 bits | the ordinal: 0 is None, then the four named variants at 1..4; an ordinal past 4 is spare and refuses |
| `mask` flags | 5 bits | every pattern 0..31 is legal |

A whole packet ends per §3 (`END`): its length is exactly `ceil(13 / 8)` = 2 bytes, and the final byte's unused high bits (bits 13..15) must be zero.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p01-const-enum-flags.rs`, `std` only. Besides `SLOT` and the two trial functions below, give it a small LSB-first bit writer and reader of your own (`pub` names of your choice). Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow panics there: mask with care. The trial functions never panic in any build: a broken write contract returns `Err`, it is never a debug-only assertion.
2. Test: `internal/codegen/rust2/slot_p01-const-enum-flags_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p01-const-enum-flags.rs"] mod slot;` and holds `#[test]` functions. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

The two tests are `TestSlot_Rust2_P01ConstEnumFlags` and `TestSlot_Rust2_P01ConstEnumFlagsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- `encode` of state 0, mask 0 is the packet `0500` (13 bits): the constant 5 in the low 3 bits and zero everywhere else.
- `decode` of `0500` gives state 0, mask 0 and 13 bits.
- The largest packet is state 4, mask 31: `encode` gives `851f` and `decode` returns state 4, mask 31.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Rust2_P01ConstEnumFlags` must also prove these refusals through the same codec:

- a wrong constant: `decode` of `0400` refuses;
- a set reserved bit: `decode` of `0d00` refuses;
- a spare enum ordinal: `decode` of `a500` (state 5) refuses;
- a wrong packet length: `decode` of `05` (one byte) or of `050000` (three bytes) refuses;
- nonzero terminal padding: `decode` of `0520` refuses;
- an out-of-domain writer argument: `encode` of state 5, of mask 32, or of a negative value refuses (the surface takes unsigned values, so prove state 5 and mask 32).

`TestSlot_Rust2_P01ConstEnumFlagsNegativeControl`: take the valid packet `0500` in memory, set one reserved bit (giving `0d00`), and require the read of the modified packet to refuse, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `wire` for a malformed packet (wrong constant, set reserved bit, spare enum ordinal, wrong packet length, nonzero terminal padding) and `invalid_value` for an out-of-domain writer argument. On the Rust surface these are `Reason::Wire` and `Reason::InvalidValue`.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE)

- The referee copies only `internal/codegen/rust2/runtime/slot_p01-const-enum-flags.rs` next to its own `driver.rs`, which says `#[path = "slot_p01-const-enum-flags.rs"] mod slot;` and calls the functions below. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose:
  - `pub enum Reason { Wire, InvalidValue }` (exactly these two variants: the driver matches them exhaustively; derives are up to you)
  - `pub fn encode(state: u64, mask: u64) -> Result<(Vec<u8>, u64), Reason>` — `Ok((bytes, 13))` with the two packet bytes; `Err(Reason::InvalidValue)` for a state past 4 or a mask past 31.
  - `pub fn decode(raw: &[u8]) -> Result<(u64, u64, u64), Reason>` — `Ok((state, mask, 13))`; `Err(Reason::Wire)` for every malformed packet above.
- The referee's driver passes the request as a token line (tokens as argv and as a matching line on stdin): `encode Sample STATE MASK` returns `ok 13 HEX`, `decode Sample HEX` returns `ok 13 STATE MASK`, a malformed packet returns `refuse wire` and an out-of-domain writer argument returns `refuse invalid_value`. HEX is lowercase hexadecimal, a hyphen for zero bytes.

Return exactly these replies and never panic: a panic, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the constants/enum/flags codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
