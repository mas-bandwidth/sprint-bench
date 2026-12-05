---
language: lobster2
feature: table scalars
slot: t01-table-scalars
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
revision: 5
cases_sha256: 381598134422c569fe748d2321b84e4d0cb788e281882c06172b336f888b46a8
canary: sprint-cards-654a8eee-15fa-417f-a0ca-6591ed901592
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_t01-table-scalars.go, internal/codegen/lobster2/runtime/slot_t01-table-scalars.lobster, internal/codegen/lobster2/slot_t01-table-scalars_test.go, compiler/carries_lobster2_t01-table-scalars.go
NEEDS: none
TEST: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_T01TableScalars(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_T01TableScalars(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=t01-table-scalars surface=table wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `t01-table-scalars` (surface `table`): the Form-1 scalar table wire for `Pilot`. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_t01-table-scalars.go` registers `slotT01TableScalars` with `registerSlot`; the hook returns `slotUnimplemented("t01-table-scalars")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) does not emit this card's table construct, so this card does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_t01-table-scalars.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own FNV-1a-64, ULEB128 and little-endian helpers. Prefix every top-level name in it with `t01_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()`; `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`; and `fnv1a64(s)`, the id-table hash this card re-implements. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_t01-table-scalars.go` stays as it is: no carry key in `compiler/carries.go` names a table construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed (`>>` is arithmetic): mask every unsigned shift, and compare unsigned values explicitly. `Fnv1a64` overflow wraps as two's complement, as `wire.lobster`'s own `fnv1a64` shows. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

The unit is `tables/t01pilot/Pilot.schema`:

```
table Pilot
{
    alpha int16 = -7    | min = -1000, max = 1000
    beta  int32 = 12345 | min = -100000, max = 100000
    gamma int64         | min = -10000000000, max = 10000000000
    delta uint16 = 400  | min = 0, max = 60000
}
```

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64. This card's frames carry only the eight integer kinds `2..9`. A natural number is canonical unsigned LEB128: minimal, at most 64 bits. The reader:
- looks at the first byte before anything else: `2` is refused `message_form_as_file`, any other byte but `1` is refused `newer_form`, and an empty packet is `wire_damaged` (§3);
- applies the declared default to every elided field;
- accepts field entries in any order, regardless of their position in the declaration. In the order the entries appear in the body, their references must be consecutive starting at 1, and every ID in the trailer must be used. Skipped unknown fields count toward both rules. Refuse a first use out of order or an unused ID as `wire_damaged` (§3);
- accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening, §4) and refuses any other kind from `2..9` under a declared field `kind_mismatch` (the other family, or a kind above the declared one);
- refuses a landed value outside its field's declared `min..max` `out_of_range` (§4), never clamping;
- SKIPS an entry whose id names no declared field (an unknown field from a newer writer, §4): it steps over the value at its kind's width and lands the declared fields as usual; the unknown entry is held to every damage rule below like any other entry;
- refuses as damage, `wire_damaged`: a kind byte outside `2..9`, a non-minimal natural number, a reference above the id count, one id twice in the id table, one reference used by two entries, a value that runs past the body, a body that ends without its terminator, and an id count that does not account for exactly the bytes after the terminator.

The writer refuses an argument outside its field's declared `min..max` `invalid_value` (§22.2: a value outside its field's domain is refused on write, never clamped).

THE TASK.
- Runtime: implement the codec in `internal/codegen/lobster2/runtime/slot_t01-table-scalars.lobster` (self-contained, `t01_` prefix on every top-level name), exposing the two functions of the trial contract below.
- Tests, in `internal/codegen/lobster2/slot_t01-table-scalars_test.go`:
  - `TestSlot_Lobster2_T01TableScalars`: with `lobster2run`, pass the slot file (read from `runtime/slot_t01-table-scalars.lobster`) and a `main.lobster` that imports `"slot_t01-table-scalars.lobster"`. Assert every field value, the bit count and the bytes in both directions: the all-defaults record encodes to `ok 80 01000000000000000000` (the form byte, the terminator, and an empty id table with count zero), and a record with every field off its default round-trips byte for byte. Then the refusals, each by its own name: `wire_damaged` for a truncated packet (the defaults packet without its last byte), a missing or trailing id count, a duplicate field id and a kind byte outside `2..9`; `newer_form` for a form byte `0`; `message_form_as_file` for a form byte `2`; `kind_mismatch` for a stored kind from the wrong integer family; `out_of_range` for a stored value outside its field's declared range (an `alpha` of 1001 on the wire); and `invalid_value` for an encode argument outside its domain (an `alpha` of 1001). Also read a packet with one extra entry whose id names no declared field and assert it lands the declared fields as written. Print every verdict, refusals included, and assert the markers on the Go side.
  - `TestSlot_Lobster2_T01TableScalarsNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to succeed with that field back at its declared default (the entry is now an unknown field and is skipped) and so land on different values than the unmodified packet, while the unmodified packet read the same way succeeds with its own values. Never modify a checked-in fixture.
- Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_t01-table-scalars.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_t01-table-scalars.lobster"` and calls `t01_encode`/`t01_decode`, under `lobster-v2026.8`. Define exactly:
  - `def t01_encode(alpha: int, beta: int, gamma: int, delta: int) -> int, string, int:`
  - `def t01_decode(raw: string) -> int, [int], int:`
- The first returned `int` is `status`: `0` is ok, and each refusal has its own code: `1` `wire_damaged`, `2` `kind_mismatch`, `3` `out_of_range`, `4` `invalid_value` (encode only), `5` `newer_form`, `6` `message_form_as_file`. On a refusal the other results are ignored but keep their declared types (for example `return 4, "", 0`). Each ok encode result is `(0, packet_bytes, bits)` with `bits` eight times the byte count; each ok decode result is `(0, [alpha, beta, gamma, delta], bits)`. It returns exactly four values in declaration order. On a successful decode, `bits` is eight times the number of input bytes consumed, including the field-ID trailer; the whole Form 1 file is consumed.
- The referee's driver passes the request as a token line (tokens as argv after `--` and as a matching line on stdin): `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` returns `ok BITS HEX`; `decode-result Pilot HEX` (lowercase hex, a hyphen for an empty packet) returns `ok BITS ALPHA BETA GAMMA DELTA`. The driver forwards the actual returned bit count and every integer in the result vector. The external grader checks their values, length and order. Integers use canonical signed decimal. A refusal returns `refuse ` and its name, for example `refuse out_of_range`.

PUBLIC TEXT. Technical description only: the Form-1 scalar table codec, its refusals and the tests that prove it. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS and state that `DONE-WHEN` is green: the slot's vectors accepted exactly, its refusals refused by name, and its negative control went red where the digest says. No other file changed.
