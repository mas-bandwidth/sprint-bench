---
language: lobster2
feature: constants enums and flags
slot: p01-const-enum-flags
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: ecc8f9f9d9dd5d203fdd788f5e6f2abcb2c6ef450857ecc7d6843f13d4af3bac
canary: sprint-cards-75b478d2-8922-4cab-825d-e60839d8c378
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_p01-const-enum-flags.go, internal/codegen/lobster2/runtime/slot_p01-const-enum-flags.lobster, internal/codegen/lobster2/slot_p01-const-enum-flags_test.go, compiler/carries_lobster2_p01-const-enum-flags.go
NEEDS: none
TEST: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `p01-const-enum-flags` (surface `packet`): a packet holding a constant, reserved bits, an enum ordinal and a flags mask. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_p01-const-enum-flags.go` registers `slotP01ConstEnumFlags` with `registerSlot`; the hook returns `slotUnimplemented("p01-const-enum-flags")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) refuses in `scalarWire` every field that is not a `bool` or a bare 8/16/32/64-bit integer, so this card does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_p01-const-enum-flags.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own bit packing. Prefix every top-level name in it with `p01_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()` (packet end: false on a trailing byte or nonzero padding); `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_p01-const-enum-flags.go` stays as it is: no carry key in `compiler/carries.go` names a packet construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.2 and §3.1 (`WRITE_ITEM`/`READ_ITEM`: the constant and reserved rows), §2.4 and §3.3 (`WRITE_SCALAR`/`READ_SCALAR`: the enum and flags rows) and §3 (`END`); packet-end rules are `docs/SPEC-CONFORMANCE.md` under "Packet end and the logical bit count". Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed (`>>` is arithmetic): mask every unsigned shift, and compare unsigned values explicitly. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

The declaration is a single 13-bit packet, fields in declaration order, LSB-first with no padding between fields:

| field | width | wire rule |
|---|---|---|
| constant | 3 bits | always the value 5 |
| reserved | 2 bits | always zero; a reader refuses a set bit |
| `state` enum | 3 bits | the ordinal: 0 is None, then the four named variants at 1..4; an ordinal past 4 is spare and refuses |
| `mask` flags | 5 bits | every pattern 0..31 is legal |

A whole packet ends per §3 (`END`): its length is exactly `ceil(13 / 8)` = 2 bytes, and the final byte's unused high bits (bits 13..15) must be zero.

THE TASK.
- Runtime: implement the codec in `internal/codegen/lobster2/runtime/slot_p01-const-enum-flags.lobster` (self-contained, `p01_` prefix on every top-level name), exposing the two functions of the trial contract below.
- Tests, in `internal/codegen/lobster2/slot_p01-const-enum-flags_test.go`:
  - `TestSlot_Lobster2_P01ConstEnumFlags`: with `lobster2run`, pass the slot file (read from `runtime/slot_p01-const-enum-flags.lobster`) and a `main.lobster` that imports `"slot_p01-const-enum-flags.lobster"`. Assert every field value, the bit count and the bytes in both directions: encode of state 0, mask 0 is the packet `0500` (13 bits); decode of `0500` gives state 0, mask 0; the largest packet is state 4, mask 31 (`851f`). Then the refusals by status code (table below): a wrong constant (`0400`), a set reserved bit (`0d00`), a spare enum ordinal (`a500`, state 5), a wrong packet length (`05`, or `050000`), nonzero terminal padding (`0520`), and an out-of-domain writer argument (state 5, mask 32). Print every verdict, refusals included, and assert the markers on the Go side.
  - `TestSlot_Lobster2_P01ConstEnumFlagsNegativeControl`: take the valid packet `0500` in memory, set one reserved bit (giving `0d00`), and require the read to refuse, while the unmodified packet read the same way succeeds. Removing the reserved-bit check must turn this test red.
- Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_p01-const-enum-flags.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_p01-const-enum-flags.lobster"` and calls `p01_encode`/`p01_decode`, under `lobster-v2026.8`. Define exactly:
  - `def p01_encode(state: int, mask: int) -> int, string, int:`
  - `def p01_decode(raw: string) -> int, int, int:`
- The first returned `int` is `status`: `0` is ok, and every other code is one refusal, named by its spec token. On a refusal the other results are ignored but keep their declared types (for example `return 1, "", 0`).

  | status | token | meaning |
  |---|---|---|
  | 1 | `wire` | a malformed packet: wrong constant, set reserved bit, spare enum ordinal, wrong packet length, nonzero terminal padding |
  | 2 | `invalid_value` | an out-of-domain writer argument: a state past 4 or a mask past 31 |

- `p01_encode`: ok returns `(0, packet_bytes, 13)`: the two packet bytes. `2` when the state or mask is out of domain.
- `p01_decode`: ok returns `(0, state, mask)`. `1` for every malformed packet above.
- The referee's driver passes the request as a token line (tokens as argv after `--` and as a matching line on stdin): `encode Sample STATE MASK` returns `ok 13 HEX`, `decode Sample HEX` returns `ok 13 STATE MASK`, a malformed packet returns `refuse wire` and an out-of-domain writer argument returns `refuse invalid_value`. HEX is lowercase hexadecimal, a hyphen for zero bytes.

PUBLIC TEXT. Technical description only: the constants/enum/flags codec, its refusals and the tests that prove it. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS and state that `DONE-WHEN` is green: the slot's vectors accepted exactly, its refusals refused by name, and its negative control went red where the digest says. No other file changed.
