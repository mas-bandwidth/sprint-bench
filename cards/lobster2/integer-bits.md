---
language: lobster2
feature: integer bits
slot: p02-int-bits
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 4720f652fe89d8e92f398fced3082d5bd6d849303d3eea94e6483bbba4888b3d
canary: sprint-cards-c2f69103-5070-4c2c-ab3c-3f69da25804a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_p02-int-bits.go, internal/codegen/lobster2/runtime/slot_p02-int-bits.lobster, internal/codegen/lobster2/slot_p02-int-bits_test.go, compiler/carries_lobster2_p02-int-bits.go
NEEDS: none
TEST: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P02IntBits(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=$LOBSTER go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P02IntBits(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=p02-int-bits surface=packet wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `p02-int-bits` (surface `packet`): raw `bits(N)` fields and bare unsigned integers on the packet wire. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_p02-int-bits.go` registers `slotP02IntBits` with `registerSlot`; the hook returns `slotUnimplemented("p02-int-bits")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) refuses in `scalarWire` every field that is not a `bool` or a bare 8/16/32/64-bit integer: a `bits(N)` field is "not yet ported (type kind ...)", and a ranged integer is "not yet ported (ranged integer)" (so the `ProbeBits` type, whose `sensor` and `nonce` carry full-range bounds, cannot be generated either). This card therefore does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_p02-int-bits.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own bit packing. Prefix every top-level name in it with `p02_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()` (packet end: false on a trailing byte or nonzero padding); `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_p02-int-bits.go` stays as it is: no carry key in `compiler/carries.go` names a packet construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is docs/SPEC.md §4.3 and §4.6, and docs/PACKET-WIRE-ALGORITHM.md §1.1 (PUT_BITS / GET_BITS), §1.4 (groups wider than 32), §2.4 (the `bits(N)` and bare `intN`/`uintN` rows) and §3.3. Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`). `int` is signed 64-bit, `string` is the byte buffer, and the bitwise operators are signed (`>>` is arithmetic): mask every unsigned shift, and compare unsigned values explicitly. A 64-bit field value of 2^63 or more is a negative `int`; `number_to_string(v, 10, 1)` prints the unsigned decimal of an `int` (its hex output is uppercase). Never hardcode a fixture's bytes or bit counts in the runtime or the test.
- `bits(N)` (N in 1..64) and a bare `uintN`: `PUT_VALUE(value, N)`: exactly N bits, LSB-first; wider than 32 bits, the low 32 bits go first, then the high N-32.
- A value fits width w iff w == 64, or 0 <= value < 2^w as an unsigned quantity (a negative `int` never fits a width below 64). Writing a value that does not fit is refused as `invalid_value` (docs/SPEC.md §5.1, the write contract: row 2 for `bits(N)`, row 11 for a bare `uintN`, and the recommended write-side name in row 10), never truncated.
- A packet of fields reads them in declaration order. A field that runs past the end of the bytes refuses as `past_end` (exhaustion: `bits_read + n <= 8 * num_bytes` checked first). After the last field the packet end holds (docs/PACKET-WIRE-ALGORITHM.md §3, `end()`; the refusal names are those of `third_party/serialize.py/conformance/end.txt`): a whole byte left over refuses as `trailing_data` (checked first), and a set bit among the final byte's unused high bits refuses as `nonzero_padding`.

THE TASK. Corpus:
- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the golden of `ProbeBits` in `examples/Wire.schema`: field widths 9, 33, 64, 32, 64 (`small bits(9)`, `boundary bits(33)`, `wide bits(64)`, and `sensor`/`nonce`, full-range `uint32`/`uint64` whose bits_required equals their width, so they ride as 32 and 64 raw bits). Decoding it gives small=511, boundary=8589934591, wide=18364758544493064720, sensor=4294967295, nonce=18446744073709551615 (unsigned decimal).
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order. Decoding it gives b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164.

Tests, in `internal/codegen/lobster2/slot_p02-int-bits_test.go`:
- `TestSlot_Lobster2_P02IntBits`:
  - With `lobster2run`, pass `probebits.bin`, `bench_bits.bin`, the slot file (read from `runtime/slot_p02-int-bits.lobster`) and a `main.lobster` that imports `"slot_p02-int-bits.lobster"`. It decodes each golden with `p02_decode` and the widths above and prints every value (unsigned decimal) and the bit count; the Go side asserts each value against the lists above and the count against the `.bits` file. It then writes the decoded values back with `p02_encode` and the test requires the same bytes and bit count. Assert every field value, not only the bytes.
  - Round-trip edge widths 1, 32, 33 and 64 with the values 0 and all ones of the width.
  - Refusals, each by its status code (table below): `probebits.bin` short by its final byte (`past_end`), `probebits.bin` with one extra zero byte appended (`trailing_data`), `bench_bits.bin` with a bit set in the four unused high bits of its final byte (`nonzero_padding`), and `p02_encode` of a value that does not fit its width (for example 512 in `bits(9)`, 4294967296 in a width of 32, a negative `int` in a width of 63) (`invalid_value`).
- `TestSlot_Lobster2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, drop its final byte, and require the read to refuse as `past_end`. Removing the exhaustion check must turn this test red, never a silent accept or zero-filled values.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_p02-int-bits.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_p02-int-bits.lobster"` and calls `p02_decode`/`p02_encode`, under `lobster-v2026.8`. Define exactly:
  - `def p02_decode(widths: [int], raw: string) -> int, [int], int:`
  - `def p02_encode(widths: [int], values: [int]) -> int, string, int:`
- `widths` lists the field widths in declaration order, each in 1..64. `raw` is a binary string of packet bytes. `values` holds one `int` per width, the 64-bit pattern of the unsigned value (a value of 2^63 or more arrives negative).
- The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` END writes a bare REFUSE, `docs/SPEC.md` §5.1 rows 2 and 11 say only "refused", and SPEC §5.1 row 10's read-side `out_of_range` is not accepted. The first returned `int` is `status`: `0` is ok, and every nonzero status returns one refusal token:

  | return shape | token | where the token is spelled at BASE |
  |---|---|---|
  | returns status 1 | `past_end` | a read past the packet end: `third_party/serialize.py/conformance/bits.txt:154` (`expect refused past_end`) |
  | returns status 2 | `nonzero_padding` | a set bit among the final byte's unused bits: `third_party/serialize.py/conformance/end.txt:14` |
  | returns status 3 | `trailing_data` | a whole byte left after the last field: `third_party/serialize.py/conformance/end.txt:11,39` |
  | returns status 4 | `invalid_value` | a write of a value the declaration does not admit: `docs/SPEC.md` §5.1 line 2645 (row 10's write-side name; this contract's choice for rows 2 and 11) |

- `p02_decode`: ok returns `(0, values, total_bits)`: one value per width, each the unsigned value's 64-bit pattern, and `total_bits` the sum of the widths. In this order: `1` when `raw.length * 8 < total_bits`; `3` when `raw.length > (total_bits + 7) / 8`; `2` when a bit after the last field is set.
- `p02_encode`: ok returns `(0, packet_bytes, total_bits)`: `(total_bits + 7) / 8` bytes, the unused high bits of the final byte zero. `4` when a value does not fit its width, or `values.length != widths.length`.
- On a refusal the other two results are ignored but keep their declared types (for example `return 1, [], 0`).

PUBLIC TEXT. Technical description only: the constructs this slot names, their wire encoding, the oracle corpus, the named refusals, and the negative control. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS, state that `DONE-WHEN` is green (the corpus accepted exactly, the refusals refused and the negative control red where the brief says), and confirm the foundation suite (`-skip TestSlot_`) is still green.
