---
language: lobster2
feature: packet arrays
slot: p07-packet-arrays
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 988f6ed6edc9aaeba6b3ce7d04f5c81d84a1739b7b91da2a4cb0b816310a7e63
canary: sprint-cards-803d6226-a65e-40f2-8b5f-80e82b129f12
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_p07-packet-arrays.go, internal/codegen/lobster2/runtime/slot_p07-packet-arrays.lobster, internal/codegen/lobster2/slot_p07-packet-arrays_test.go, compiler/carries_lobster2_p07-packet-arrays.go
NEEDS: none
TEST: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `p07-packet-arrays` (surface `packet`): fixed and counted arrays of bare `uint16` on the packet wire. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_p07-packet-arrays.go` registers `slotP07PacketArrays` with `registerSlot`; the hook returns `slotUnimplemented("p07-packet-arrays")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) refuses in `scalarWire` every field that is not a `bool` or a bare 8/16/32/64-bit integer, so this card does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_p07-packet-arrays.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own bit packing. Prefix every top-level name in it with `p07_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()` (packet end: false on a trailing byte or nonzero padding); `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_p07-packet-arrays.go` stays as it is: no carry key in `compiler/carries.go` names a packet construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is `docs/SPEC.md` §4.3 (the bare `uintN` and array rows) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.1 (`bits_required`), §2.3 (the fixed and counted array rule), §2.4 (the bare `uintN` row), §3 (`END`), §3.2 (`GET_RANGED`, the count read) and §3.3 (the array read). Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed (`>>` is arithmetic): mask every unsigned shift, and compare unsigned values explicitly. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

The field is an array of bare `uint16`. Two shapes:

- A fixed array `[N]uint16` has no count prefix: exactly N elements, each 16 raw bits, in order. The logical bit count is `16 * N`.
- A counted array `[Min..Max]uint16` carries the element count first: the count code `count - Min` in `bits_required(0, Max - Min)` bits, then the elements with no intervening alignment. The logical bit count is `bits_required(0, Max - Min) + 16 * count`.

The bounds are arguments, not constants: `N >= 1` for a fixed array and `0 <= Min < Max` for a counted one (`docs/SPEC.md` §4.6 makes every other declaration a compile error, so the codec is never called with one). `Min` may be 0, and then the empty list is a legal value: its packet is the count code alone.

Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero. A read whose count code is above the declared span refuses before reading any element; it never clamps. A read refuses at its first failure, in read order, and the refusal's exact token is part of the result: a count code or an element that runs past the end of the packet is `past_end`; a count code above the span is `value_out_of_range`, even when the packet is also too short for any element; after the last element, a whole byte left over is `trailing_data` whatever its bits are, and only when no whole byte is left is a set unused bit `nonzero_padding`.

THE TASK.
- Runtime: implement the codec in `internal/codegen/lobster2/runtime/slot_p07-packet-arrays.lobster` (self-contained, `p07_` prefix on every top-level name), exposing the two functions of the trial contract below.
- Tests, in `internal/codegen/lobster2/slot_p07-packet-arrays_test.go`:
  - `TestSlot_Lobster2_P07PacketArrays`: with `lobster2run`, pass the slot file (read from `runtime/slot_p07-packet-arrays.lobster`) and a `main.lobster` that imports `"slot_p07-packet-arrays.lobster"`. Assert every element, the bit count and the bytes in both directions: fixed `encode` of `1,2,3,4` for `[4]uint16` is `ok 64 0100020003000400` and decoding that image returns the same elements; counted `encode` of `1,2` for `[2..6]uint16` is `ok 35 0800100000` (the zero count code in 3 bits, then the two elements) and decoding returns them; `encode counted 0 6 -` is `ok 3 00` while `encode counted 2 6 -` refuses. Then the refusals by status code (table below): a spare count code (`decode counted 2 6 07`, `value_out_of_range` before reading any elements), a fixed array with the wrong element count (`invalid_value`), a counted array outside its bounds (`invalid_value`), an element outside `uint16` (`invalid_value`), a packet shorter than the field (`past_end`), a whole byte longer (`trailing_data`), and nonzero terminal padding (`nonzero_padding`). Print every verdict, refusals included, and assert the markers on the Go side.
  - `TestSlot_Lobster2_P07PacketArraysNegativeControl`: take the valid counted packet `0800100000` (`[2..6]uint16`) in memory, set the three count bits at the bottom of its first byte so the count code is 7 (the first byte becomes `0f`, the packet `0f00100000`), and require the read to refuse as `value_out_of_range`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.
- Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_p07-packet-arrays.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_p07-packet-arrays.lobster"` and calls `p07_encode`/`p07_decode`, under `lobster-v2026.8`. Define exactly:
  - `def p07_encode(counted: bool, min: int, max: int, values: [int]) -> int, string, int:`
  - `def p07_decode(counted: bool, min: int, max: int, raw: string) -> int, [int], int:`
- The first returned `int` is `status`: `0` is ok, and every other code is one refusal, named by its spec token. On a refusal the other results are ignored but keep their declared types (for example `return 1, [], 0`). Each ok encode result is `(0, packet_bytes, bits)`; each ok decode result is `(0, values, bits)`, with `bits` the logical bit position just after the last element.

  | status | token | meaning |
  |---|---|---|
  | 1 | `past_end` | a packet shorter than the field |
  | 2 | `nonzero_padding` | a set unused bit in the final byte |
  | 3 | `trailing_data` | a whole byte left after the field |
  | 4 | `value_out_of_range` | a read count code beyond the declared span |
  | 5 | `invalid_value` | a write-side count or element outside its domain |

- The referee's driver passes the request as a token line (tokens as argv after `--` and as a matching line on stdin): requests are five tokens, `encode|decode fixed|counted MIN MAX PAYLOAD`. For a fixed array MIN and MAX both equal its length. The bounds differ from request to request, and an element token may be negative (it reaches `p07_encode` as a negative `int`). For `encode`, PAYLOAD is the comma-separated decimal elements, or `-` for an empty list; for `decode`, PAYLOAD is the lowercase hex packet, or `-` for empty input. On success `encode` returns `ok BITS HEX` and `decode` returns `ok BITS VALUES` (the comma-separated unsigned decimal elements, or `-` for an empty list); a refusal returns `refuse <token>`, and the referee compares the token itself: each of the five is told apart from the other four.

PUBLIC TEXT. Technical description only: the packet array codec, its refusals and the tests that prove it. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS and state that `DONE-WHEN` is green: the slot's vectors accepted exactly, its refusals refused by name, and its negative control went red where the digest says. No other file changed.
