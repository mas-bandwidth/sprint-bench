---
language: rust2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 6e54193bf914ab794fe7d103e9bd9411d6e1956be1042c5857e736ebe5028557
canary: sprint-cards-04d171d2-e552-440c-a24f-a580b65835e6
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_t04-table-strings-bytes.go, internal/codegen/rust2/runtime/slot_t04-table-strings-bytes.rs, internal/codegen/rust2/slot_t04-table-strings-bytes_test.go, compiler/carries_rust2_t04-table-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# rust2-t04-table-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_t04-table-strings-bytes.go` defines `func slotT04TableStringsBytes(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("t04-table-strings-bytes")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_t04-table-strings-bytes.rs` holds only `pub const SLOT: &str = "t04-table-strings-bytes";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`; write its own helpers.
- `internal/codegen/rust2/slot_t04-table-strings-bytes_test.go` holds `TestSlot_Rust2_T04TableStringsBytes` and `TestSlot_Rust2_T04TableStringsBytesNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_t04-table-strings-bytes.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Table strings and bytes are not a compiler carry construct, so leave it as it is.

## THE STANDARD

The wire for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. The unit is `tables/t04pilot/Note.schema`:

```
table Note
{
    title   string(24)
    payload bytes(24)
    seq     int32 = 7 | min = 0, max = 1000
}
```

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64, `12` string, `14` bytes. A string value rides as a natural-number byte length then its bytes; a bytes value rides as a blob: a natural-number total length, the byte `6`, a natural-number byte length, then the payload. A string's used bytes must be well-formed UTF-8 with no `0x00` among them, and a text or bytes value longer than its declared bound (24 bytes, counted in bytes, never characters) refuses. A bytes payload is opaque: any byte values are lawful in it, `0x00` and sequences that are not UTF-8 included. A reader accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening: `seq` stored as kind `2` or `3` reads), refuses a kind above the declared one or in the other family, applies the declared default to elided fields, and refuses a value outside its declared `min..max`. A field whose id is none of the three declared ids is skipped by its kind and length and is never refused, though damage inside it still refuses (§4). A natural number is canonical unsigned LEB128: minimal, at most 64 bits.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_t04-table-strings-bytes.rs`, `std` only. Besides `SLOT`, `Reason` and the two trial functions below, give it its own FNV-1a-64, ULEB128, UTF-8 and little-endian helpers (`pub` names of your choice; `std`'s `str::from_utf8` is available). Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow panics there: use checked arithmetic and never panic in any build — a damaged frame or out-of-domain write returns `Err`.
2. Test: `internal/codegen/rust2/slot_t04-table-strings-bytes_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_t04-table-strings-bytes.rs"] mod slot;` and holds `#[test]` functions. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

The two tests are `TestSlot_Rust2_T04TableStringsBytes` and `TestSlot_Rust2_T04TableStringsBytesNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- The all-defaults record encodes through `encode Note title=s: payload=b: seq=7` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with text, bytes and a sequence value round-trips: decoding its packet reports all three values, and encoding those values reproduces the packet byte for byte. Text and byte tokens carry their payload as hex after `s:` and `b:` (`s:` with nothing after it is the empty string).

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Rust2_T04TableStringsBytes` must also prove refusals through the same codec, each with its own name (`docs/SPEC-TABLES.md` §4 for reads, §22.2 for writes):

- `wire_damaged`, a damaged frame: a truncated packet (the defaults packet without its last byte); an empty packet, a missing id count or a byte after it, a reference above the id count, a duplicate field id or one field written twice; a natural number that is not minimal, a length that runs past the packet, or a blob whose element byte is not `6` or whose total length and byte length disagree; a stored title holding a `0x00` or ill-formed UTF-8 (ill-formed text is damage); an unknown kind byte (a kind no reader can skip);
- `kind_mismatch`, a well-framed field at a kind its declaration does not accept: text carried as bytes or bytes carried as text, or a `seq` carried at kind `5` or at an unsigned kind;
- `out_of_range`, a well-framed stored `seq` outside 0..1000 (1001, or -1 at any signed kind);
- `length_over_bound`, a well-framed stored title or payload of 25 bytes;
- `invalid_value`, an encode argument outside its domain: a title or payload of 25 bytes, a `seq` outside 0..1000, a title holding a `0x00`, or ill-formed UTF-8 in a title. A missing or misspelled field token is refused by the driver before the call, with the same name, so on the Rust surface prove the value-domain cases.

`TestSlot_Rust2_T04TableStringsBytesNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to skip that field (it reads its default, so the values differ from the unmodified packet's), while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Five refusal tokens, one Rust `Reason` variant each: `wire_damaged` is `Reason::Wire`, `kind_mismatch` is `Reason::KindMismatch`, `out_of_range` is `Reason::OutOfRange`, `length_over_bound` is `Reason::LengthOverBound`, and `invalid_value` is `Reason::InvalidValue`. `encode` refuses only with `InvalidValue`; `decode` never with it. A refusal is judged by its name: a swapped name is a failed case. A form byte other than `1` has names of its own in the spec, and no case sends one.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE)

- The referee copies only `internal/codegen/rust2/runtime/slot_t04-table-strings-bytes.rs` next to its own `driver.rs`, which says `#[path = "slot_t04-table-strings-bytes.rs"] mod slot;` and calls the functions below. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose:
  - `pub enum Reason { Wire, KindMismatch, OutOfRange, LengthOverBound, InvalidValue }` (exactly these five variants: the driver matches them; derives are up to you)
  - `pub fn encode(title: &[u8], payload: &[u8], seq: i64) -> Result<(Vec<u8>, u64), Reason>` — `Ok((bytes, bits))` with `bits` eight times the byte count; `Err(Reason::InvalidValue)` for a title or payload past 24 bytes, a title with a zero byte or ill-formed UTF-8, or a `seq` outside 0..1000.
  - `pub fn decode(raw: &[u8]) -> Result<(Vec<u8>, Vec<u8>, i64, u64), Reason>` — `Ok((title, payload, seq, bits))`; `Err` with the variant named above for each refused read.
- The referee's driver passes the request as a token line (tokens as argv and as a matching line on stdin): `encode Note title=s:UTF8HEX payload=b:BYTEHEX seq=INT` returns `ok BITS HEX`; `decode Note HEX` (lowercase hex, a hyphen for an empty packet) returns `ok title=s:UTF8HEX payload=b:BYTEHEX seq=INT`. Field tokens appear in the order shown, integers in canonical signed decimal. A refusal returns `refuse NAME`, NAME the token of the variant returned.

Return exactly these replies and never panic: a panic, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the Form-1 string/bytes table codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
