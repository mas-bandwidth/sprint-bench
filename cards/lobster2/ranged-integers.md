---
language: lobster2
feature: ranged integers
slot: p03-ranged-int
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-ffe99d9d-5e77-4586-a9dd-2c15c4ece85d
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_p03-ranged-int.go, internal/codegen/lobster2/runtime/slot_p03-ranged-int.lobster, internal/codegen/lobster2/slot_p03-ranged-int_test.go, compiler/carries_lobster2_p03-ranged-int.go
NEEDS: none
TEST: env LOBSTER=/opt/nova/sdk/lobster-v2026.8/bin/lobster go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P03RangedInt(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=/opt/nova/sdk/lobster-v2026.8/bin/lobster go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P03RangedInt(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=p03-ranged-int surface=packet wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `p03-ranged-int` (surface `packet`). The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_p03-ranged-int.go` registers `slotP03RangedInt` with `registerSlot`; the hook returns `slotUnimplemented("p03-ranged-int")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) refuses every ranged field in `scalarWire` ("is not yet ported (ranged integer)"), as well as signed integers wider than the foundation carries. This card therefore does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_p03-ranged-int.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained. Besides `encode`/`decode`, give it pure helpers a test can compose with the `wire.lobster` reader and writer, for example `p03_width(lo, hi) -> int`, `p03_offset(lo, value) -> int` and `p03_value(lo, hi, offset) -> bool, int`.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()` (packet end: false on a trailing byte or nonzero padding); `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_p03-ranged-int.go` stays as it is. No carry key in `compiler/carries.go` covers a packet ranged int (the only range key, `one-sided-range`, is a table rule).
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §2.1 (bits_required), §2.4 PUT_RANGED and §3.2 GET_RANGED. Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed: mask every unsigned shift, and compare unsigned values explicitly. Never hardcode a fixture's bytes or bit counts in the runtime or the test.
- `bits_required` = 0 iff min==max, else `bitlen(max-min)` computed in the unsigned 64-bit domain (a span of 2^63 or more is negative as an `int`).
- Write offset = unsigned(value) - unsigned(min), in bits_required bits, LSB-first (low 32-bit group first).
- Read refuses iff offset > unsigned(max) - unsigned(min). Reject, never clamp.
- Unsigned domain end to end: ranges crossing zero, spans above 2^31, the full int64 span. A degenerate range (min == max) costs zero bits and reads back min; a failed stream still refuses.

THE TASK. Corpus and rules:

`testdata/wire/bench_ints.bin` (14 bytes; `testdata/wire/bench_ints.bits` holds `110`) is one packet of ten ranged `int32` fields, written in this order with these ranges (its schema file is not in this tree, and this card does not generate code from a schema: the vectors exercise the slot's runtime codec directly):

| field | min | max | bits | value in the golden |
|---|---|---|---|---|
| f0 | -100 | 100 | 8 | -37 |
| f1 | 0 | 65535 | 16 | 12345 |
| f2 | -1000000 | 1000000 | 21 | 987654 |
| f3 | 0 | 3 | 2 | 2 |
| f4 | -15 | 15 | 5 | -15 |
| f5 | 0 | 1000 | 10 | 777 |
| f6 | -2048 | 2047 | 12 | -2048 |
| f7 | 0 | 255 | 8 | 200 |
| f8 | -600000 | 600000 | 21 | -543210 |
| f9 | 0 | 100 | 7 | 99 |

Reading the golden field by field with those ranges (LSB-first, declaration order) must give exactly those ten values, consume 110 bits and pass the packet end (the last byte carries two zero padding bits); writing the ten values must reproduce the 14 bytes exactly. Assert every field value, the bit count and the bytes; a test that only copies bytes proves nothing. Read the `.bin` and `.bits` files from the repository at test time (the test may hand their bytes to the code under test); do not hard-code them in the implementation.

`examples/Types.schema` and `examples/Degenerate.schema` are not vectors for this card: they need constructs owned by slots that have not landed at this base, and `Degenerate.schema` declares no ranged field.

Tests, in `internal/codegen/lobster2/slot_p03-ranged-int_test.go`:
- `TestSlot_Lobster2_P03RangedInt`:
  - With `lobster2run`, pass `bench_ints.bin`, the slot file (read from `runtime/slot_p03-ranged-int.lobster`) and a `main.lobster` that imports `wire` and `"slot_p03-ranged-int.lobster"`. The driver decodes the ten fields with `get_value` plus your offset check and prints the values, `bits_read` and `end()`. The Go side asserts them against the values above and the `.bits` count. The driver then writes the values back and the test requires the same bytes and bit count.
  - With a `main.lobster` that imports only the slot file, exercise `encode`/`decode` on a shifted range, a range crossing zero with a span above 2^31, the full span `[-9223372036854775807 - 1, 9223372036854775807]` and a singleton.
  - Refusals: an all-ones offset above the span (for example `"\xff"` for `[-100, 100]`), offsets 6 and 7 for `[0, 5]`, nonzero padding bits, a byte string that is too short or too long, `hi < lo`, and an encode value outside the range.
- `TestSlot_Lobster2_P03RangedIntNegativeControl`: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (f0's offset becomes 255, above its span of 200), and require the driver to report that read refused. Removing the offset check must turn this test red, never a silent accept or a clamp.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_p03-ranged-int.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_p03-ranged-int.lobster"` and calls `encode`/`decode`, under `lobster-v2026.8`. Define:
  - `def encode(lo: int, hi: int, value: int) -> int, string, int:`
  - `def decode(lo: int, hi: int, raw: string) -> int, int, int:`
- The first returned `int` is `status`. `0` is ok, returning `(0, lowercase_hex_str, bits)` on `encode` and `(0, decoded_int, bits)` on `decode` (`raw` is a binary string of packet bytes). On `encode`, `status == 1` is `"range"` (`hi < lo`, `value < lo` or `value > hi`). On `decode`, `status == 1` is `"wire"` (`hi < lo`, `length(raw) != (bits + 7) / 8`, nonzero unused high bits, or unsigned `offset > span`). LSB-first, never clamped.

PUBLIC TEXT. Technical description only: the constructs this slot names, their wire encoding, the oracle corpus, the named refusals, and the negative control. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS, state that `DONE-WHEN` is green (the corpus accepted exactly, the refusals refused and the negative control red where the brief says), and confirm the foundation suite (`-skip TestSlot_`) is still green.
