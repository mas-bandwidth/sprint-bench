---
language: java2
feature: table scalars
slot: t01-table-scalars
base: 70fdd43492804abd52db2d1023b802ead400d023
schema: https://github.com/mas-bandwidth/schema
revision: 5
canary: sprint-cards-4d856da3-17c2-4785-a726-7f9f181d2dfd
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 75cb7d73a32cb2e6dbdafc7556ea7e2d0dd79cf5099a6f18462e60440c433616
---
tier: pro
BASE: 70fdd43492804abd52db2d1023b802ead400d023
PATHS: internal/codegen/java2/slot_t01-table-scalars.go, internal/codegen/java2/runtime/slot_t01-table-scalars.java, internal/codegen/java2/slot_t01-table-scalars_test.go, compiler/carries_java2_t01-table-scalars.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_T01TableScalars(|NegativeControl)$" ./internal/codegen/java2/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_T01TableScalars(|NegativeControl)$" ./internal/codegen/java2/
TAGS: lang=java2 slot=t01-table-scalars surface=table wave=secondary base_sha=70fdd43492804abd52db2d1023b802ead400d023

# java2-t01-table-scalars

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `java2` target is a Go generator under `internal/codegen/java2` (behind the build tag `schema_leg_java2`) with pre-wired slot stubs. This card fills the `t01-table-scalars` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. The unit is `tables/t01pilot/Pilot.schema`:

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

On a read, resolve each reference through its id-table entry. Materialize omitted fields at their declared defaults, including when there are no entries. A field's position among the written entries does not identify it. References to this flat record's fields must be in first-use order as required by §3 of the wire standard. A reference beyond the id count, a repeated reference, or a non-first-use ordering refuses as `wire_damaged`. Every directory entry must be referenced by the time the terminator is read. An unused directory entry refuses as `wire_damaged`. The writer emits the present fields in schema declaration order.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/java2/java2.go` (a shared file, outside PATHS) emits only marker classes and never calls a slot hook, so this card cannot make `schema generate --lang java2` emit this table. Do not try, and do not edit `java2.go`. The runtime file is what this card delivers. The foundation runtime already implements the Form-1 frame in its own runtime; the slot file may not reference it (see below), so it carries its own reader and writer for this layout.

## THE TASK

- `internal/codegen/java2/runtime/slot_t01-table-scalars.java`: `package schema;` with a package-private `final class T01` holding the trial method below. The referee compiles it with only its own `Driver.java` (`javac --release 21 -encoding UTF-8 -d classes Driver.java slot_t01-table-scalars.java`), without the foundation runtime, so the file must use `java.*` only and must not reference `schema.BitReader`, `schema.BitWriter`, `Refused` or any other runtime class. Keep every class in it non-`public` (the file name is not a class name).
- `internal/codegen/java2/slot_t01-table-scalars.go` registers `registerSlot("t01-table-scalars", func() error {...})`. Nothing calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_java2_t01-table-scalars.go`: leave it without a registration (it is a `package compiler` file with only its build tag). Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/java2/slot_t01-table-scalars_test.go`: replace both failing stubs. Add a small helper in this test file following `java2run`'s pattern: in `t.TempDir()`, write the slot file (read from `runtime/slot_t01-table-scalars.java` in the package directory) and a test main in `package schema` (for example `schema/SlotMain.java`), compile with `javac --release 21 -encoding UTF-8 -d classes ...`, run `java -cp classes schema.SlotMain`, and assert its output in Go. Keep the build and run under a timeout as `java2run` does.

The two tests are `TestSlot_Java2_T01TableScalars` and `TestSlot_Java2_T01TableScalarsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- The all-defaults record encodes through `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with every field off its default round-trips: decoding its packet reports all four values, and encoding those values reproduces the packet byte for byte.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Java2_T01TableScalars` must also check these refusals through the same codec:

- a truncated packet (the defaults packet without its last byte);
- a wrong form byte, a missing or trailing id count, or a duplicate field id;
- a structurally valid packet with a scalar outside its field's declared range refuses as `out_of_range` (§4);
- an unknown kind byte, or a stored kind from the wrong integer family;
- a write of a canonical integer outside its field's declared bounds refuses as `invalid_value` (§22.2). A missing or misspelled field token refuses as `wire_damaged` under the trial API.

`TestSlot_Java2_T01TableScalarsNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to refuse or land on different values than the unmodified packet, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

A structurally damaged packet or malformed trial request returns `refuse wire_damaged`. A valid packet carrying a scalar outside the reader's declared range returns `refuse out_of_range`. A numeric value outside the writer's declared range returns `refuse invalid_value`.

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee compiles the slot file with its own `Driver.java` under JDK 21 and runs it, one request per process. The tokens arrive as argv and as a matching line on stdin. The slot class exposes one method:

- `static String run(String[] tokens)` on `schema.T01` returns the reply text without its newline. Requests and success replies:
  - `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` returns `ok BITS HEX`;
  - `decode Pilot HEX` (lowercase hex, a hyphen for an empty packet) returns `ok alpha=INT beta=INT gamma=INT delta=INT`.
- Field tokens appear in the order shown, integers in canonical signed decimal. A successful write reports eight times the byte count as BITS. A refusal returns `refuse TOKEN` using the names above.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the Form-1 scalar table codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
