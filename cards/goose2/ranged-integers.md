---
language: goose2
feature: ranged integers
slot: p03-ranged-int
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-06e5db97-3586-4c5d-8be5-7b036cbb36b9
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p03-ranged-int.go, internal/codegen/goose2/runtime/slot_p03-ranged-int.goose, internal/codegen/goose2/slot_p03-ranged-int_test.go, compiler/carries_goose2_p03-ranged-int.go
NEEDS: none
TEST: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P03RangedInt(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P03RangedInt(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p03-ranged-int surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p03-ranged-int.go` only calls `registerSlot("p03-ranged-int")`. The shared emitter `goose2.go` (outside PATHS) already emits UNSIGNED ranged fields (`scalarField`: offset from min, span check on read), but refuses every signed integer ("signed integers are not yet ported"). A slot hook cannot change that, so this card does not reach `Generate` for signed ranges (`BenchInts` below is all `int32`). The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p03-ranged-int.goose` is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no use of any other runtime declaration (`BitReader`, `get_value`, ...), and names that cannot collide with the core (prefix helpers with `p03_`). Put the arithmetic in pure helpers (for example `p03_span(lo, hi) -> i64, u64`, `p03_offset(lo, value) -> u64`, `p03_value(lo, hi, offset) -> bool, i64`), which a test composes with the core reader and writer. The foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) must stay green.
- Core runtime (goose2::): `bit_reader(data)`, `get_value(r, n) -> u64` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read`, `reader_end(r) -> bool` (packet end: trailing byte or nonzero padding is false), `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `w.bits_written`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p03-ranged-int.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`), `mustContain(t, got, want)` and `emit(t, base, schemaText)`. The slot test at base is `package goose2`; change its package clause to `goose2_test` to use them.

## THE STANDARD

Work only from the specification, never from an existing port. The port plan is `docs/PORT-GOOSE2.md`. This slot is governed by `docs/SPEC.md` §4.3 and `docs/PACKET-WIRE-ALGORITHM.md` §2.1, §2.4 (PUT_RANGED), §3.2 (GET_RANGED).

- bits_required = 0 iff min==max, else bitlen(max-min) computed in the unsigned 64-bit domain.
- Write offset = unsigned(value) - unsigned(min), in bits_required bits, LSB-first (low 32-bit group first).
- Read refuses iff offset > unsigned(max) - unsigned(min). Reject, never clamp.
- Unsigned domain end to end: ranges crossing zero, spans above 2^31, the full int64 span (`as!` wraps). A degenerate range (min == max) costs zero bits and reads back min; a failed stream still refuses.
- Never hardcode fixture bytes: the test reads the `.bin`/`.bits` fixtures from the workspace.

## THE TASK

Corpus and rules:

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

Tests, in `internal/codegen/goose2/slot_p03-ranged-int_test.go`:

- `TestSlot_Goose2_P03RangedInt`:
  - A Goose driver run with `goose2run` decodes `bench_ints.bin` (passed in `files`, read with `embed_file`) field by field: `get_value` over the core reader, then your offset check. It prints the ten values, `bits_read` and `reader_end`. The Go side asserts them against the values above and the `.bits` count. The driver then writes the values back and the test requires the same bytes and bit count.
  - Compile the slot file alone exactly as the trial driver does: pass it as `p03.goose` beside a `main.goose` that starts with `import .p03;`, and exercise `encode`/`decode` on a shifted range, a range crossing zero with a span above 2^31, the full span `[-9223372036854775807 - 1, 9223372036854775807]` and a singleton.
  - Refusals: an all-ones offset above the span (for example the byte `255` for `[-100, 100]`), offsets 6 and 7 for `[0, 5]`, nonzero padding bits, a byte slice that is too short or too long, `hi < lo`, and an encode value outside the range.
- `TestSlot_Goose2_P03RangedIntNegativeControl`: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (f0's offset becomes 255, above its span of 200), and require the driver to report that read refused. Removing the offset check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p03-ranged-int.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p03.goose`, and builds a driver that does `import .p03;` and calls `encode`/`decode` unqualified, under `goose-v2026.2`. Define:
  - `struct P03 { status: i64, value: i64, bits: i64, n: i64, bytes: u8[8] }`
  - `fn encode(lo: i64, hi: i64, value: i64) -> P03`
  - `fn decode(lo: i64, hi: i64, raw: u8[:]) -> P03`
- `status == 0` is ok. On `encode` it sets `n` (the encoded byte length, `0..8`), `bytes[0..n]` (LSB-first, zero high padding bits) and `bits` (the bit width); on `decode` it sets `value` and `bits`. An `encode` range refusal (`hi < lo || value < lo || value > hi`) returns `status = 2`. A `decode` wire refusal (`hi < lo`, `raw.len != (bits + 7) / 8`, nonzero unused high bits, or unsigned `offset > span`) returns `status = 1`. Never clamp.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`-skip TestSlot_`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
