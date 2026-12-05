---
language: rust2
feature: table scalars
slot: t01-table-scalars
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
revision: 5
cases_sha256: 4bb9979def220c51b005123f4ff6e752c2ca7505d584842a0a9f0696334c66cc
canary: sprint-cards-276b4dc3-a999-425f-af0a-bf4faebd921a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_t01-table-scalars.go, internal/codegen/rust2/runtime/slot_t01-table-scalars.rs, internal/codegen/rust2/slot_t01-table-scalars_test.go, compiler/carries_rust2_t01-table-scalars.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_T01TableScalars(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_T01TableScalars(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=t01-table-scalars surface=table wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# rust2-t01-table-scalars

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_t01-table-scalars.go` defines `func slotT01TableScalars(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("t01-table-scalars")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_t01-table-scalars.rs` holds only `pub const SLOT: &str = "t01-table-scalars";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`; write its own helpers.
- `internal/codegen/rust2/slot_t01-table-scalars_test.go` holds `TestSlot_Rust2_T01TableScalars` and `TestSlot_Rust2_T01TableScalarsNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_t01-table-scalars.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Table scalars are not a compiler carry construct, so leave it as it is.

## THE STANDARD

The wire for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. This task covers a flat integer-only record. Writers may reorder fields, omit defaults, or add unknown integer fields of kinds 2 through 9. Compound values and other known scalar kinds are outside this slot. The unit is `tables/t01pilot/Pilot.schema`:

```
table Pilot
{
    alpha int16 = -7    | min = -1000, max = 1000
    beta  int32 = 12345 | min = -100000, max = 100000
    gamma int64         | min = -10000000000, max = 10000000000
    delta uint16 = 400  | min = 0, max = 60000
}
```

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64. A reader accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening), applies the declared default to elided fields, and refuses a value outside its declared `min..max`. A natural number is canonical unsigned LEB128: minimal, at most 64 bits.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_t01-table-scalars.rs`, `std` only. Besides `SLOT`, `Reason` and the two trial functions below, implement FNV-1a-64, ULEB128 and little-endian encoding and decoding in this module. You choose how to organize these operations and whether to expose helpers. Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow panics there: use checked arithmetic and never panic in any build — a damaged frame or out-of-domain write returns `Err`.
2. Test: `internal/codegen/rust2/slot_t01-table-scalars_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_t01-table-scalars.rs"] mod slot;` and holds `#[test]` functions. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

The two tests are `TestSlot_Rust2_T01TableScalars` and `TestSlot_Rust2_T01TableScalarsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- The all-defaults record encodes through `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with every field off its default round-trips: decoding its packet reports all four values, and encoding those values reproduces the packet byte for byte.

## REFUSALS AND NEGATIVE CONTROL

Exercise the codec in the two named Go tests, including both endpoints of a field range and a value immediately outside it. The reader resolves each entry through the id table, including fields it skips. Skip a well-framed undeclared integer field, including its payload, and continue with the following known fields. Accept known entries in any writer order. On encode, emit this schema’s non-default fields in declaration order. Undeclared fields have no argument in the encode API. Default any known field that is absent. In the negative control change the id of a present, non-default field into an undeclared id; decoding still succeeds and that field takes its default. The unchanged packet retains its original value.

The following names form the Rust slot's observable contract. For single-fault inputs:

- An encode argument outside a declared inclusive range returns `Reason::InvalidValue` (`invalid_value`, §22.2).
- A decoded compatible integer outside the declared range returns `Reason::OutOfRange` (`out_of_range`, §4). A known field stored in the other integer family or at a wider kind returns `Reason::KindMismatch` (`kind_mismatch`).
- A nonempty file whose form byte is 2 returns `Reason::MessageFormAsFile` (`message_form_as_file`); any other non-1 form byte returns `Reason::NewerForm` (`newer_form`). Check the form before the length of the trailer.
- Empty input, damaged framing, an undefined kind byte, a malformed or unused id-table entry, and a repeated id (declared or undeclared) return `Reason::Wire` (`wire_damaged`). References are first-use ordered. Every id must be consumed exactly once in this flat integer body. An unknown id carrying a supported integer kind is valid.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE)

The external driver compiles your runtime module with Rust 1.98.1, edition 2021 and only `std`. Expose `pub const SLOT: &str = "t01-table-scalars";`, which the external driver reads, the six public variants of `Reason` named above, and these functions:

- `pub fn encode(alpha: i64, beta: i64, gamma: i64, delta: i64) -> Result<(Vec<u8>, u64), Reason>`
- `pub fn decode(raw: &[u8]) -> Result<(i64, i64, i64, i64, u64), Reason>`

The last successful result is the logical bit count, eight times the number of bytes. The driver calls the native functions and reports the four fields, the resulting bytes and/or bit count, and the refusal token as appropriate. No JSON parser or command-line program is needed in your submission. The referee also calls the hook registered as `t01-table-scalars` on an empty unit; it must return a nil file map and nil error.

## PUBLIC TEXT

Describe the Form-1 integer table codec, its refusal rules and its tests.

## REPORT

List the changed paths, both named public test results and the outcome of the negative control.
