---
language: moo2
feature: ranged integers
slot: p03-ranged-int
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-9970e643-287c-4e35-975b-a3512e768476
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p03-ranged-int.go, internal/codegen/moo2/runtime/slot_p03-ranged-int.moo, internal/codegen/moo2/slot_p03-ranged-int_test.go, compiler/carries_moo2_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P03RangedInt(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P03RangedInt(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p03-ranged-int surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

# moo2-p03-ranged-int

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above: the `moo2` code generation target, registered as `--lang moo2` behind `//go:build schema_leg_moo2` (compiler/target_moo2.go). It emits Moo 1.3.0 scripts from `internal/codegen/moo2` (docs/PORT-MOO2.md). Moo 1.3.0 is specified under `docs/lang/moo/` (README.md, DESIGN.md, DETERMINISM.md, PATCHES.md); read those pages before writing Moo. A Moo `number` is Q48.16 fixed point: integers below 2^47 are exact, so a 64-bit integer must be held as two 32-bit halves (as the foundation does) or as a decimal string, never as one number. `bit32` supplies 32-bit bitwise operations. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/moo2/slot_p03-ranged-int.go` registers `registerSlot("p03-ranged-int", func() error { return unimplementedSlot("p03-ranged-int") })`. `Generate` (in the shared `internal/codegen/moo2/moo2.go`, outside PATHS) refuses these fields in `classify`: signed integers ("signed integers are not ported yet") and every ranged unsigned field that is not full-range ("ranged integers are not ported yet"). Nothing at base calls the registered hook, so it cannot change that either. This card therefore does not reach `Generate`: the Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/moo2/runtime/slot_p03-ranged-int.moo` is used in two ways, and must work in both:
  1. `runtimeSource` (`internal/codegen/moo2/runtime.go`) concatenates `runtime.moo` and every `runtime/slot_*.moo` (in file-name order, so other slot stubs follow this one), then the generated sources and the test driver, into ONE chunk. In that chunk `Moo2` is the runtime's top-level local table. A top-level `return` here would end the chunk's syntax and break every moo2 test.
  2. The trial driver loads the same file on its own (contract below), where `Moo2` is nil.
  So guard the two uses on `Moo2`, for example `if Moo2 ~= nil then <define Moo2 helpers> else return { encode = encode, decode = decode } end` (a `return` inside a block is legal anywhere). The base stub's unguarded `function Moo2.slot_p03_ranged_int()` would fail standalone; replace it. The foundation suite (`go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`) must stay green.
- Foundation runtime (`runtime.moo`): `Moo2.writer_new(maxbytes)`, `Moo2.put_value(w, lo, hi, n)` (n in 1..64; the value is a `(lo, hi)` pair of 32-bit halves, low group first), `Moo2.finish(w)` returns `(bytes, bits_written)`; `Moo2.reader_new(data, num_bytes)`, `Moo2.get_value(r, n)` returns `(lo, hi)`, `r.bits_read`, `Moo2.end_read(r)` (packet end: trailing byte or nonzero padding refuses). `Moo2.refuse(reason)` and `Moo2.invalid(reason)` raise `{ kind = Moo2.REFUSED | Moo2.INVALID, reason = ... }`.
- `compiler/carries_moo2_p03-ranged-int.go` stays as it is. No carry key in `compiler/carries.go` covers a packet ranged int (the only range key, `one-sided-range`, is a table rule).
- `internal/codegen/moo2/foundation_test.go` (same package and build tag) provides `moo2run(t, generated, driver)` and `mustPass(t, generated, driver)` (runs runtime + generated + driver as one chunk under `moo`; `mustPass` requires exit 0 and `PASS` on stdout), `mooBinary(t)`, `mooBytes(b)` (a Moo string literal of raw bytes) and `readFixture(t, rel)`. `slotRuntimeFS` (runtime.go) embeds `runtime/*.moo`.

## THE STANDARD

docs/SPEC.md §4.3 (ranged integers) and docs/PACKET-WIRE-ALGORITHM.md §2.1 (bits_required), §2.4 (PUT_RANGED) and §3.2 (GET_RANGED):

- bits_required = 0 iff min==max, else bitlen(max-min) computed in the unsigned 64-bit domain.
- Write offset = unsigned(value) - unsigned(min), in bits_required bits, LSB-first (low 32-bit group first).
- Read refuses iff offset > unsigned(max) - unsigned(min). Reject, never clamp.
- Unsigned domain end to end: ranges crossing zero, spans above 2^31, the full int64 span. A degenerate range (min == max) costs zero bits and reads back min; a failed stream still refuses.
- Read fixtures from testdata/ at test time (`readFixture`); never hardcode fixture bytes in the runtime or the test. Keep the runtime byte-deterministic and off platform libm.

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

Tests, in `internal/codegen/moo2/slot_p03-ranged-int_test.go`:

- `TestSlot_Moo2_P03RangedInt`:
  - With `mustPass(t, nil, driver)`, decode `testdata/wire/bench_ints.bin` field by field with your ranged read over the foundation reader. Assert the ten values (as decimal strings), that `bits_read` equals the `.bits` count, and that `end_read` accepts. Write the values back with your ranged write and require `finish` to return the same bytes and bit count.
  - Load the standalone file exactly as the trial driver does: write it from `slotRuntimeFS` into `t.TempDir()`, then run `moo slot_p03-ranged-int.moo` (must exit 0) and a `main.moo` that does `require("./slot_p03-ranged-int")` and checks `encode`/`decode`. Cover a shifted range, a range crossing zero with a span above 2^31, the full span `["-9223372036854775808", "9223372036854775807"]` and a singleton.
  - Refusals: an all-ones offset above the span (for example the byte `0xff` for `["-100", "100"]`), offsets 6 and 7 for `["0", "5"]`, nonzero padding bits, a byte string that is too short or too long, `hi < lo`, an unparsable integer, and an encode value outside the range.
- `TestSlot_Moo2_P03RangedIntNegativeControl`: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (f0's offset becomes 255, above its span of 200), and require reading that copy to raise a `Moo2.REFUSED` error. Removing the offset check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC MOO CALL SURFACE).
- The referee copies `internal/codegen/moo2/runtime/slot_p03-ranged-int.moo` alone into an empty directory. It requires `moo slot_p03-ranged-int.moo` to exit 0, then loads the file with `require("./slot_p03-ranged-int")` on `moo-v1.3.0`. The module must return the table `{ encode = encode, decode = decode }`; no other file is present.
  - `encode(lo, hi, value)` takes three decimal integer strings (int64 range). On success it returns two values, `(lowercase_hex_str, bits_int)`. When the value is out of range, `hi < lo`, or an integer is unparsable, it returns the single string `"range"`.
  - `decode(lo, hi, raw)` takes two decimal integer strings and a raw byte string. On success it returns two values, `(canonical_decimal_integer_str, bits_int)`. It returns the single string `"wire"` when the byte length is not `(bits_required + 7) // 8` (a singleton needs `raw == ""`), unused high bits are set, the offset is above the span, or `hi < lo`. LSB-first, never clamped.

## PUBLIC TEXT

Ranged integers encode value minus min in bits_required(min,max) bits, in the unsigned domain end to end, low group first. The read rejects, never clamps, an offset above the span; a degenerate range costs zero bits and a failed stream still refuses.

## REPORT

When the slot is done, report the DONE-WHEN command exiting 0, confirm the foundation suite (`-skip TestSlot_`) is still green, and list the edited files in PATHS.
