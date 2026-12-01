---
language: lobster2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-2d3ca571-d90b-45dc-ae9a-d3f9f163f706
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_p08-packet-structs-unions.go, internal/codegen/lobster2/runtime/slot_p08-packet-structs-unions.lobster, internal/codegen/lobster2/slot_p08-packet-structs-unions_test.go, compiler/carries_lobster2_p08-packet-structs-unions.go
NEEDS: none
TEST: env LOBSTER=/opt/nova/sdk/lobster-v2026.8/bin/lobster go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=/opt/nova/sdk/lobster-v2026.8/bin/lobster go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `p08-packet-structs-unions` (surface `packet`): the `ArmsDisagree` and `HoldsUneven` packet layouts. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_p08-packet-structs-unions.go` registers `slotP08PacketStructsUnions` with `registerSlot`; the hook returns `slotUnimplemented("p08-packet-structs-unions")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) refuses in `scalarWire` every field that is not a `bool` or a bare 8/16/32/64-bit integer, so this card does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_p08-packet-structs-unions.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own bit packing. Prefix every top-level name in it with `p08_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()` (packet end: false on a trailing byte or nonzero padding); `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_p08-packet-structs-unions.go` stays as it is: no carry key in `compiler/carries.go` names a packet construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is `docs/SPEC.md` §4.3 (the field table) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.4 (`WRITE_SCALAR`), §3.3 (`READ_SCALAR`) and §3 (`END`). The two layouts are the packet types `ArmsDisagree` and `HoldsUneven` of `examples/Joins.schema`. Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed (`>>` is arithmetic): mask every unsigned shift, and compare unsigned values explicitly. The 37-bit arm fits a signed `int`; never let a wider intermediate overflow. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

Bits pack LSB-first, fields in wire order, each field at its declared width with no padding:

| layout | fields in wire order |
|---|---|
| `ArmsDisagree` | LEAD (5 bits), FLAG (1 bit), then A (11 bits) when FLAG = 1 or B (3 bits) when FLAG = 0, then TAIL (7 bits). Both A and B are passed on encode; the untaken side consumes zero bits and reads back as zero. |
| `HoldsUneven` | LEAD (5 bits), TAG (2 bits), then the selected arm, then TAIL (11 bits). TAG = 0 selects None (zero payload bits, ARM = 0 on the wire surface), TAG = 1 selects a 3-bit arm, TAG = 2 selects a 37-bit arm. TAG = 3 refuses on decode. |

A whole packet ends per §3 (`END`, finished once, after the tail): a whole byte left after the packet body refuses as `trailing_data`, and that check takes precedence over a set bit in the unused portion of the final byte, which refuses as `nonzero_padding`. A field running past the end of the packet refuses as `past_end`. A bad union tag ends decoding at the tag.

THE TASK.
- Runtime: implement the codec in `internal/codegen/lobster2/runtime/slot_p08-packet-structs-unions.lobster` (self-contained, `p08_` prefix on every top-level name), exposing the four functions of the trial contract below.
- Tests, in `internal/codegen/lobster2/slot_p08-packet-structs-unions_test.go`:
  - `TestSlot_Lobster2_P08PacketStructsUnions`: with `lobster2run`, pass the slot file (read from `runtime/slot_p08-packet-structs-unions.lobster`) and a `main.lobster` that imports `"slot_p08-packet-structs-unions.lobster"`. Assert every field value, the bit count and the bytes in both directions against the public vectors: `encode ArmsDisagree 21 0 1234 5 99` is `ok 16 55c7`; `encode ArmsDisagree 21 1 1234 5 99` is `ok 24 b534c7`; `encode HoldsUneven 21 0 0 1500` is `ok 18 15ee02`; `encode HoldsUneven 21 1 5 1500` is `ok 21 b57217`; `encode HoldsUneven 21 2 123456789012 1500` is `ok 55 550a8d4c5fce5d`; each decode returns the same fields with the untaken `ArmsDisagree` side read back as zero. Then the refusals by status code (table below): a bad union tag (`value_out_of_range`, decoding stops at the tag), a short field (`past_end`), a trailing whole byte (`trailing_data`, taking precedence over nonzero final-byte padding), nonzero terminal padding (`nonzero_padding`), and out-of-domain writer arguments (`invalid_value`: a LEAD of 32, an A of 2048 on the taken side, a TAG of 3 on encode, an arm past its width, a TAIL past its width). Print every verdict, refusals included, and assert the markers on the Go side.
  - `TestSlot_Lobster2_P08PacketStructsUnionsNegativeControl`: take the valid wide packet `550a8d4c5fce5d` in memory, drop its last byte, and require the read to refuse as `past_end`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.
- Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_p08-packet-structs-unions.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_p08-packet-structs-unions.lobster"` and calls the functions below, under `lobster-v2026.8`. Define exactly:
  - `def p08_encode_arms(lead: int, flag: int, a: int, b: int, tail: int) -> int, string, int:`
  - `def p08_decode_arms(raw: string) -> int, [int], int:`
  - `def p08_encode_holds(lead: int, tag: int, arm: int, tail: int) -> int, string, int:`
  - `def p08_decode_holds(raw: string) -> int, [int], int:`
- The first returned `int` is `status`: `0` is ok, and every other code is one refusal, named by its spec token. On a refusal the other results are ignored but keep their declared types (for example `return 1, "", 0`). Each ok encode result is `(0, packet_bytes, bits)`. Each ok decode result is `(0, values, bits)` with `values` the fields in wire order (`[lead, flag, a, b, tail]` for ArmsDisagree, `[lead, tag, arm, tail]` for HoldsUneven) and `bits` the logical packet bits before final-byte padding.

  | status | token | meaning |
  |---|---|---|
  | 1 | `past_end` | a short field |
  | 2 | `nonzero_padding` | a set bit in the final byte's unused portion |
  | 3 | `trailing_data` | a whole byte after the packet body (takes precedence over padding) |
  | 4 | `value_out_of_range` | a union tag of 3 on decode |
  | 5 | `invalid_value` | a write-side value outside its field's domain |

- The driver speaks `tools/line_bridge.py`'s token line (tokens as argv after `--` and as a matching line on stdin): `encode ArmsDisagree LEAD FLAG A B TAIL` returns `ok BITS HEX`; `decode ArmsDisagree HEX` returns `ok BITS LEAD FLAG A B TAIL`; `encode HoldsUneven LEAD TAG ARM TAIL` returns `ok BITS HEX`; `decode HoldsUneven HEX` returns `ok BITS LEAD TAG ARM TAIL`. Numbers are unsigned decimal with no leading zeros; HEX is lowercase with two digits per byte, and an empty packet is `-`.

PUBLIC TEXT. Technical description only: the packet struct/union codec, its refusals and the tests that prove it. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS and state that `DONE-WHEN` is green: the slot's vectors accepted exactly, its refusals refused by name, and its negative control went red where the digest says. No other file changed.
