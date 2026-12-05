---
language: rust2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
revision: 2
canary: sprint-cards-643d1a4b-964f-48b7-a1a7-089d7d23d63d
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p08-packet-structs-unions.go, internal/codegen/rust2/runtime/slot_p08-packet-structs-unions.rs, internal/codegen/rust2/slot_p08-packet-structs-unions_test.go, compiler/carries_rust2_p08-packet-structs-unions.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# rust2-p08-packet-structs-unions

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p08-packet-structs-unions.go` defines `func slotP08PacketStructsUnions(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p08-packet-structs-unions")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p08-packet-structs-unions.rs` holds only `pub const SLOT: &str = "p08-packet-structs-unions";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`, so it cannot `use` the shared runtime's `BitWriter`/`BitReader`; write its own.
- `internal/codegen/rust2/slot_p08-packet-structs-unions_test.go` holds `TestSlot_Rust2_P08PacketStructsUnions` and `TestSlot_Rust2_P08PacketStructsUnionsNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p08-packet-structs-unions.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Packet structs and unions are not a compiler carry construct, so leave it as it is.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the field table) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.4 (`WRITE_SCALAR`), §3.3 (`READ_SCALAR`) and §3 (`END`). The two layouts are the packet types `ArmsDisagree` and `HoldsUneven` of `examples/Joins.schema`.

Bits pack LSB-first, fields in wire order, each field at its declared width with no padding:

| layout | fields in wire order |
|---|---|
| `ArmsDisagree` | LEAD (5 bits), FLAG (1 bit), then A (11 bits) when FLAG = 1 or B (3 bits) when FLAG = 0, then TAIL (7 bits). Both A and B are passed on encode; the untaken side consumes zero bits and reads back as zero. |
| `HoldsUneven` | LEAD (5 bits), TAG (2 bits), then the selected arm, then TAIL (11 bits). TAG = 0 selects None (zero payload bits, ARM = 0 on the wire surface), TAG = 1 selects a 3-bit arm, TAG = 2 selects a 37-bit arm. TAG = 3 refuses on decode. |

A whole packet ends per §3 (`END`, finished once, after the tail): a whole byte left after the packet body refuses as `trailing_data`, and that check takes precedence over a set bit in the unused portion of the final byte, which refuses as `nonzero_padding`. A field running past the end of the packet refuses as `past_end`. A bad union tag ends decoding at the tag.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p08-packet-structs-unions.rs`, `std` only. Besides `SLOT`, `Reason` and the four trial functions below, give it its own small LSB-first bit writer and reader (`pub` names of your choice). Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow panics there: use checked arithmetic and never panic in any build — a broken write contract returns `Err`.
2. Test: `internal/codegen/rust2/slot_p08-packet-structs-unions_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p08-packet-structs-unions.rs"] mod slot;` and holds `#[test]` functions. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

The two tests are `TestSlot_Rust2_P08PacketStructsUnions` and `TestSlot_Rust2_P08PacketStructsUnionsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

| encode tokens | reply |
|---|---|
| `encode ArmsDisagree 21 0 1234 5 99` | `ok 16 55c7` |
| `encode ArmsDisagree 21 1 1234 5 99` | `ok 24 b534c7` |
| `encode HoldsUneven 21 0 0 1500` | `ok 18 15ee02` |
| `encode HoldsUneven 21 1 5 1500` | `ok 21 b57217` |
| `encode HoldsUneven 21 2 123456789012 1500` | `ok 55 550a8d4c5fce5d` |

Each `decode` of those packets returns the same fields (`ok BITS LEAD FLAG A B TAIL` / `ok BITS LEAD TAG ARM TAIL`), with the untaken `ArmsDisagree` side read back as zero.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Rust2_P08PacketStructsUnions` must also prove these refusals through the same codec:

- a bad union tag: `decode HoldsUneven` of a packet whose TAG is 3 refuses as `value_out_of_range`, and decoding stops at the tag;
- a short field: dropping the last byte of the 55-bit wide packet refuses as `past_end`;
- a trailing whole byte refuses as `trailing_data`, and that verdict takes precedence over nonzero final-byte padding;
- nonzero terminal padding refuses as `nonzero_padding`;
- an out-of-domain writer argument refuses as `invalid_value`: a LEAD of 32, an A of 2048 on the taken side, a TAG of 3 on encode, an arm past its width, or a TAIL past its width.

`TestSlot_Rust2_P08PacketStructsUnionsNegativeControl`: take the valid wide packet `550a8d4c5fce5d` in memory, drop its last byte, and require the read to refuse as `past_end`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `past_end` (a short field), `value_out_of_range` (a union tag of 3 on decode), `trailing_data` (a whole byte after the packet body; it takes precedence over padding), `nonzero_padding` (a set bit in the final byte's unused portion) and `invalid_value` (a write-side value outside its field's domain). On the Rust surface these are the `Reason` variants of the same names.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE)

- The referee copies only `internal/codegen/rust2/runtime/slot_p08-packet-structs-unions.rs` next to its own `driver.rs`, which says `#[path = "slot_p08-packet-structs-unions.rs"] mod slot;` and calls the functions below. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose:
  - `pub enum Reason { PastEnd, NonzeroPadding, TrailingData, ValueOutOfRange, InvalidValue }` (exactly these five variants: the driver matches them exhaustively; derives are up to you)
  - `pub fn encode_arms(lead: u64, flag: u64, a: u64, b: u64, tail: u64) -> Result<(Vec<u8>, u64), Reason>` and `pub fn decode_arms(raw: &[u8]) -> Result<(u64, u64, u64, u64, u64, u64), Reason>` returning `Ok((bits, lead, flag, a, b, tail))`.
  - `pub fn encode_holds(lead: u64, tag: u64, arm: u64, tail: u64) -> Result<(Vec<u8>, u64), Reason>` and `pub fn decode_holds(raw: &[u8]) -> Result<(u64, u64, u64, u64, u64), Reason>` returning `Ok((bits, lead, tag, arm, tail))`.
- The referee's driver passes the request as a token line (tokens as argv and as a matching line on stdin): `encode ArmsDisagree LEAD FLAG A B TAIL` returns `ok BITS HEX`; `decode ArmsDisagree HEX` returns `ok BITS LEAD FLAG A B TAIL`; `encode HoldsUneven LEAD TAG ARM TAIL` returns `ok BITS HEX`; `decode HoldsUneven HEX` returns `ok BITS LEAD TAG ARM TAIL`. Numbers are unsigned decimal with no leading zeros; HEX is lowercase with two digits per byte, and an empty packet is `-`. BITS counts the logical packet bits before final-byte padding. A refusal returns `refuse <token>`.

Return exactly these replies and never panic: a panic, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the packet struct/union codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
