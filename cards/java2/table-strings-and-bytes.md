---
language: java2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: 70fdd43492804abd52db2d1023b802ead400d023
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-b5041104-f282-4aba-8aef-9edb504b1df8
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 37df9e4b238de76b478147a635ba5d55987478929e68c58e89976e616e78076a
---
tier: pro
BASE: 70fdd43492804abd52db2d1023b802ead400d023
PATHS: internal/codegen/java2/slot_t04-table-strings-bytes.go, internal/codegen/java2/runtime/slot_t04-table-strings-bytes.java, internal/codegen/java2/slot_t04-table-strings-bytes_test.go, compiler/carries_java2_t04-table-strings-bytes.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/java2/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/java2/
TAGS: lang=java2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=70fdd43492804abd52db2d1023b802ead400d023

# java2-t04-table-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `java2` target is a Go generator under `internal/codegen/java2` (behind the build tag `schema_leg_java2`) with pre-wired slot stubs. This card fills the `t04-table-strings-bytes` slot and edits only the files in PATHS; touch no shared file.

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

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64, `12` string, `14` bytes. A string value rides as a natural-number byte length then its bytes; a bytes value rides as a blob: a natural-number total length, the byte `6`, a natural-number byte length, then the payload. A string's used bytes must be well-formed UTF-8 with no interior `0x00`, and a text or bytes value longer than its declared bound refuses. A reader accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening), applies the declared default to elided fields, and refuses a value outside its declared `min..max`. A natural number is canonical unsigned LEB128: minimal, at most 64 bits.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/java2/java2.go` (a shared file, outside PATHS) emits only marker classes and never calls a slot hook, so this card cannot make `schema generate --lang java2` emit this table. Do not try, and do not edit `java2.go`. The runtime file is what this card delivers. The foundation runtime already implements the Form-1 frame in its own runtime; the slot file may not reference it (see below), so it carries its own reader and writer for this layout.

## THE TASK

- `internal/codegen/java2/runtime/slot_t04-table-strings-bytes.java`: `package schema;` with a package-private `final class T04` holding the trial method below. The referee compiles it with only its own `Driver.java` (`javac --release 21 -encoding UTF-8 -d classes Driver.java slot_t04-table-strings-bytes.java`), without the foundation runtime, so the file must use `java.*` only and must not reference `schema.BitReader`, `schema.BitWriter`, `Refused` or any other runtime class. Keep every class in it non-`public` (the file name is not a class name).
- `internal/codegen/java2/slot_t04-table-strings-bytes.go` registers `registerSlot("t04-table-strings-bytes", func() error {...})`. Nothing calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_java2_t04-table-strings-bytes.go`: leave it without a registration (it is a `package compiler` file with only its build tag). Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/java2/slot_t04-table-strings-bytes_test.go`: replace both failing stubs. Add a small helper in this test file following `java2run`'s pattern: in `t.TempDir()`, write the slot file (read from `runtime/slot_t04-table-strings-bytes.java` in the package directory) and a test main in `package schema` (for example `schema/SlotMain.java`), compile with `javac --release 21 -encoding UTF-8 -d classes ...`, run `java -cp classes schema.SlotMain`, and assert its output in Go. Keep the build and run under a timeout as `java2run` does.

The two tests are `TestSlot_Java2_T04TableStringsBytes` and `TestSlot_Java2_T04TableStringsBytesNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- The all-defaults record encodes through `encode Note title=s: payload=b: seq=7` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with text, bytes and a sequence value round-trips: decoding its packet reports all three values, and encoding those values reproduces the packet byte for byte. Text and byte tokens carry their payload as hex after `s:` and `b:` (`s:` with nothing after it is the empty string).

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Java2_T04TableStringsBytes` must also prove refusals through the same codec; every damaged frame refuses as `wire_damaged`:

- a truncated packet (the defaults packet without its last byte);
- a wrong form byte, a missing or trailing id count, or a duplicate field id;
- a stored value outside its field's declared domain (a `seq` of 1001, a title of 25 bytes, a title holding an interior `0x00`, or ill-formed UTF-8 in a title);
- an unknown kind byte, or a text value carried at the wrong kind;
- an encode argument outside its domain (a title of 25 bytes, an interior `0x00`, ill-formed UTF-8, or a missing or misspelled field token).

`TestSlot_Java2_T04TableStringsBytesNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to refuse or land on different values than the unmodified packet, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

The one refusal token is `wire_damaged`, for every damaged frame and every out-of-domain encode argument these rules cover.

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee compiles the slot file with its own `Driver.java` under JDK 21 and runs it, one request per process. The tokens arrive as argv and as a matching line on stdin. The slot class exposes one method:

- `static String run(String[] tokens)` on `schema.T04` returns the reply text without its newline. Requests and success replies:
  - `encode Note title=s:UTF8HEX payload=b:BYTEHEX seq=INT` returns `ok BITS HEX`;
  - `decode Note HEX` (lowercase hex, a hyphen for an empty packet) returns `ok title=s:UTF8HEX payload=b:BYTEHEX seq=INT`.
- Field tokens appear in the order shown, integers in canonical signed decimal. A successful write reports eight times the byte count as BITS. A refusal returns `refuse wire_damaged`.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the Form-1 string/bytes table codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
