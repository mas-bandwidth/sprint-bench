---
language: lobster2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
revision: 4
cases_sha256: 8843ff606ec7070d9c34a32561c27260da75629c19505fd6b91017858eb71ec9
canary: sprint-cards-d207ab7b-bc19-4c80-83db-47253ffd24b6
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_t04-table-strings-bytes.go, internal/codegen/lobster2/runtime/slot_t04-table-strings-bytes.lobster, internal/codegen/lobster2/slot_t04-table-strings-bytes_test.go, compiler/carries_lobster2_t04-table-strings-bytes.go
NEEDS: none
TEST: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `t04-table-strings-bytes` (surface `table`): the Form-1 string/bytes table wire for `Note`. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_t04-table-strings-bytes.go` registers `slotT04TableStringsBytes` with `registerSlot`; the hook returns `slotUnimplemented("t04-table-strings-bytes")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) does not emit this card's table construct, so this card does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_t04-table-strings-bytes.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own FNV-1a-64, ULEB128, UTF-8 and little-endian helpers. Prefix every top-level name in it with `t04_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)`, `r.failed`, `r.bits_read` and `r.end()`; `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`; `fnv1a64(s)`, the id-table hash this card re-implements; and `utf8_ok(s)`, a strict Table 3-7 model this card re-implements. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_t04-table-strings-bytes.go` stays as it is: no carry key in `compiler/carries.go` names a table construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed (`>>` is arithmetic): mask every unsigned shift, and compare unsigned values explicitly. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

The unit is `tables/t04pilot/Note.schema`:

```
table Note
{
    title   string(24)
    payload bytes(24)
    seq     int32 = 7 | min = 0, max = 1000
}
```

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64, `12` string, `14` bytes. This flat slot covers the eight integer kinds, string and arrays of bytes. Other compound types are outside its scope. References are first-use ordered. Every id in this flat scalar body must be used exactly once. A string value rides as a natural-number byte length then its bytes; a bytes value rides as a blob: a natural-number total length, the byte `6`, a natural-number byte length, then the payload. A string's used bytes must be well-formed UTF-8 with no interior `0x00`, and a text or bytes value longer than its declared bound refuses. A reader accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening), applies the declared default to elided fields, and refuses a value outside its declared `min..max`. An entry whose id is no declared field's is an unknown field: a reader skips it by its kind (the kind's constant width, or the length a string or a blob carries), applies no declared bound to it, and never refuses it for being unknown. A writer refuses the same out-of-domain values a reader does: a `seq` outside `0..1000`, a title or payload longer than 24 bytes, a title that is ill-formed UTF-8 or holds `0x00`. A natural number is canonical unsigned LEB128: minimal, at most 64 bits.

THE TASK.
- Runtime: implement the codec in `internal/codegen/lobster2/runtime/slot_t04-table-strings-bytes.lobster` (self-contained, `t04_` prefix on every top-level name), exposing the two functions of the trial contract below.
- Tests, in `internal/codegen/lobster2/slot_t04-table-strings-bytes_test.go`:
  - `TestSlot_Lobster2_T04TableStringsBytes`: with `lobster2run`, pass the slot file (read from `runtime/slot_t04-table-strings-bytes.lobster`) and a `main.lobster` that imports `"slot_t04-table-strings-bytes.lobster"`. Assert every field value, the bit count and the bytes in both directions: the all-defaults record encodes to `ok 80 01000000000000000000`, and a record with text, bytes and a sequence value round-trips byte for byte. Then the refusals, each by its own status (contract below): `wire_damaged` for a truncated packet (the defaults packet without its last byte), a missing or trailing id count, a duplicate field id, a title holding an interior `0x00` or ill-formed UTF-8, an undefined kind byte; `message_form_as_file` for form byte 2 and `newer_form` for any other non-1 form byte, even on a one-byte input; `kind_mismatch` for an incompatible defined field or element kind; `out_of_range` for a stored `seq` of 1001; `length_over_bound` for a stored title of 25 bytes; and `invalid_value` for an encode argument outside its domain (a title of 25 bytes, an interior `0x00`, ill-formed UTF-8, a `seq` of 1001). Print every verdict, refusals included, and assert the markers on the Go side.
  - `TestSlot_Lobster2_T04TableStringsBytesNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so that one entry's id names no declared field, and require the read to succeed with that entry skipped (its field reads back as the declared default, the other fields and the bit count unchanged), while the unmodified packet read the same way returns every written value. Never modify a checked-in fixture.
- Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_t04-table-strings-bytes.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_t04-table-strings-bytes.lobster"` and calls `t04_encode`/`t04_decode`, under `lobster-v2026.8`. Define exactly:
  - `def t04_encode(title: string, payload: string, seq: int) -> int, string, int:`
  - `def t04_decode(raw: string) -> int, string, string, int, int:`
- The first returned `int` is `status`; `0` is ok. `t04_encode` has one refusal: `1`, named `invalid_value` (SPEC-TABLES §22.2), for any argument outside the declaration. `t04_decode` has six named statuses (§3–4): `1`, `wire_damaged`, for a damaged frame (empty input, the framing, the id table, an undefined kind, a non-canonical natural number, text that is ill-formed UTF-8 or holds `0x00`); `2`, `out_of_range`, for an undamaged frame whose `seq` is outside `0..1000`; `3`, `length_over_bound`, for an undamaged frame whose title or payload is longer than 24 bytes; `4`, `message_form_as_file`, for form byte 2; `5`, `newer_form`, for any other non-1 form byte; and `6`, `kind_mismatch`, for a defined kind incompatible with a known field or array element. A file with at least one byte checks the form before reading the trailer. Within a Form-1 frame with multiple faults, any one of those faults may be reported. On a refusal the other results are ignored but keep their declared types (for example `return 1, "", 0`). Each ok encode result is `(0, packet_bytes, bits)` with `bits` eight times the byte count; each ok decode result is `(0, title_bytes, payload_bytes, seq, bits)` with `bits` eight times the byte count of `raw`.
- The referee's driver passes the request as a token line (tokens as argv after `--` and as a matching line on stdin): `encode Note title=s:UTF8HEX payload=b:BYTEHEX seq=INT` returns `ok BITS HEX`; `decode Note HEX` (lowercase hex, a hyphen for an empty packet) returns `ok title=s:UTF8HEX payload=b:BYTEHEX seq=INT BITS`. Field tokens appear in the order shown, integers in canonical signed decimal. A refusal returns `refuse NAME`, the name of its status above.

PUBLIC TEXT. Technical description only: the Form-1 string/bytes table codec, its refusals and the tests that prove it. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS and state that `DONE-WHEN` is green: the slot's vectors accepted exactly, its refusals refused by name, and its negative control went red where the digest says. No other file changed.
