---
language: moo2
feature: integer bits
slot: p02-int-bits
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 4720f652fe89d8e92f398fced3082d5bd6d849303d3eea94e6483bbba4888b3d
canary: sprint-cards-b631f736-2276-4c6f-9574-96da9ef5a6ca
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p02-int-bits.go, internal/codegen/moo2/runtime/slot_p02-int-bits.moo, internal/codegen/moo2/slot_p02-int-bits_test.go, compiler/carries_moo2_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P02IntBits(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P02IntBits(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p02-int-bits surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

# moo2-p02-int-bits

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above: the `moo2` code generation target, registered as `--lang moo2` behind `//go:build schema_leg_moo2` (compiler/target_moo2.go). It emits Moo 1.3.0 scripts from `internal/codegen/moo2` (docs/PORT-MOO2.md). Moo 1.3.0 is specified under `docs/lang/moo/` (README.md, DESIGN.md, DETERMINISM.md, PATCHES.md); read those pages before writing Moo. A Moo `number` is Q48.16 fixed point: integers below 2^47 are exact, and arithmetic saturates instead of wrapping, so a 64-bit value must be held as two 32-bit halves `(lo, hi)` (value = lo + hi * 2^32, as the foundation does) or as a decimal string, never as one number: `tonumber` and decimal literals round to Q48.16, so a 20-digit decimal string must be converted digit by digit over the two halves (multiply-by-10-and-add with a carry out of the low half; repeated division by 10 for the way back), and nothing in the foundation does this for you. `bit32` supplies 32-bit bitwise operations on integer-valued numbers (results in 0..2^32-1); `//` is floor division. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/moo2/slot_p02-int-bits.go` registers `registerSlot("p02-int-bits", func() error { return unimplementedSlot("p02-int-bits") })`. Nothing at base calls the registered hook. `Generate` (in the shared `internal/codegen/moo2/moo2.go`, outside PATHS) already emits `bool`, `bits(N)` and bare or full-range unsigned fields through the foundation, and refuses signed integers in `classify` ("signed integers are not ported yet"); this card cannot change that and does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/moo2/runtime/slot_p02-int-bits.moo` is used in two ways, and must work in both:
  1. `runtimeSource` (`internal/codegen/moo2/runtime.go`) concatenates `runtime.moo` and every `runtime/slot_*.moo` (in file-name order: other slot stubs come before and after this one), then the generated sources and the test driver, into ONE chunk. In that chunk `Moo2` is the runtime's top-level local table. A top-level `return` here would end the chunk's syntax and break every moo2 test, and a top-level `local` here shares the chunk's scope with every other slot file, so keep your helpers inside a function (or `do ... end`) and give any top-level name a slot prefix (for example `local P02 = (function() ... return { encode = encode, decode = decode } end)()`).
  2. The trial driver loads the same file on its own (contract below), where `Moo2` is nil and no foundation function exists.
  So the module must be self-contained (its own bit packing over Moo's standard library) and must guard the two uses on `Moo2`, for example `if Moo2 ~= nil then Moo2.p02_int_bits = P02 else return P02 end` (a `return` inside a block is legal anywhere; `Moo2.p02_int_bits` is a free name, nothing at base uses it). The base stub's unguarded `function Moo2.slot_p02_int_bits()` would fail standalone; replace it. The foundation suite (`go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`) must stay green.
- Foundation runtime (`internal/codegen/moo2/runtime.moo`, for reference: the packet stream as the foundation writes it): `Moo2.writer_new(maxbytes)`, `Moo2.put_value(w, lo, hi, n)` (n in 1..64; low 32-bit group first), `Moo2.finish(w)` returns `(bytes, bits_written)`; `Moo2.reader_new(data, num_bytes)`, `Moo2.get_value(r, n)` returns `(lo, hi)`, `r.bits_read`, `Moo2.end_read(r)` (packet end: a whole trailing byte or nonzero unused bits refuse). These exist only in the chunk, not standalone.
- `compiler/carries_moo2_p02-int-bits.go` stays as it is.
- `internal/codegen/moo2/foundation_test.go` (same package and build tag) provides `moo2run(t, generated, driver)` and `mustPass(t, generated, driver)` (runs runtime + generated + driver as one chunk under `moo`; `mustPass` requires exit 0 and `PASS` on stdout), `mooBinary(t)`, `mooBytes(b)` (a Moo string literal of raw bytes) and `readFixture(t, rel)` (a path relative to the repository root). `slotRuntimeFS` (runtime.go) embeds `runtime/*.moo`.

## THE STANDARD

docs/SPEC.md §4.3 and §4.6, and docs/PACKET-WIRE-ALGORITHM.md §0 (bit order), §1.1 (PUT_BITS and GET_BITS), §1.4 (groups wider than 32), §2.4 (WRITE_SCALAR) and §3 (READ_PACKET and END, at the top of §3):

- `bits(N)` is `PUT_VALUE(value, N)`, N in [1,64]; wider than 32 splits low 32 bits first, then the high remainder. Bit order is LSB-first: stream bit i lives in byte i/8 at bit position i%8, fields back to back in declaration order with no padding between them.
- A bare `uintN` rides exactly N raw bits (a bare signed `intN` is the same N bits of its same-width two's complement; this card's surface is the unsigned raw value).
- The write side refuses a value that does not fit its declared width (Moo is a refusal-in-every-build leg, SPEC §5.1 rows 2 and 11) as `invalid_value`.
- The read side refuses exhaustion mid-field (`past_end`), a whole byte left after the last field (`trailing_data`, checked first), and nonzero unused bits in the final byte (`nonzero_padding`). A packet is exactly `CEIL8(total bits)` bytes.
- Refusal names. The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` END writes a bare REFUSE, `docs/SPEC.md` §5.1 rows 2 and 11 say only "refused", and SPEC §5.1 row 10's read-side `out_of_range` is not accepted. Every refusal this card returns is a single string value (no second return value), one of:
  - `past_end`: a read past the packet end (`third_party/serialize.py/conformance/end.txt` line 153, `third_party/serialize.py/conformance/bits.txt` line 154);
  - `trailing_data`: a whole byte or more left after the object, checked before the final byte's padding (`third_party/serialize.py/conformance/end.txt` lines 11 and 178);
  - `nonzero_padding`: a set unused bit in the final byte (`third_party/serialize.py/conformance/end.txt` line 14) or in an ALIGN's padding (`third_party/serialize.py/conformance/align.txt` line 86, `third_party/serialize.py/conformance/string.txt` line 137);
  - `invalid_value` (write side): a caller value the declaration does not admit (docs/SPEC.md §5.1, the writer table's row 10 names `invalid_value` as the recommended write-side name; this card uses it for every write-side range refusal);
- Read fixtures from testdata/ at test time (`readFixture`); never hardcode fixture bytes in the runtime or the test. Keep the runtime byte-deterministic.

## THE TASK

Corpus (this card does not generate code from a schema; the vectors exercise the slot's runtime codec directly, with the field widths in declaration order):

- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the golden of `ProbeBits` in `examples/Wire.schema`: widths 9, 33, 64, 32, 64 (`small bits(9)`, `boundary bits(33)`, `wide bits(64)`, full-range `sensor uint32`, full-range `nonce uint64`). Decoding it gives exactly small=511, boundary=8589934591, wide=18364758544493064720, sensor=4294967295, nonce=18446744073709551615.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }`. Decoding it gives exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164.
- For both goldens: assert every field value (as decimal strings), that the bit count equals the `.bits` file, and that encoding the values reproduces the `.bin` bytes exactly. A test that only copies bytes proves nothing.

Tests, in `internal/codegen/moo2/slot_p02-int-bits_test.go` (at base it holds the two test functions below, each a `t.Fatalf` stub; replace their bodies):

- `TestSlot_Moo2_P02IntBits`:
  - With `mustPass(t, nil, driver)`, decode both goldens with your runtime as it is published in the chunk (the same table the standalone file returns, for example `Moo2.p02_int_bits`, with the same functions and return conventions as the contract below), assert the values, and encode them back to the same bytes and bit count. The Moo driver raises `error(...)` on any mismatch and prints a line containing `PASS` at the end.
  - Load the standalone file exactly as the trial driver does: write it from `slotRuntimeFS` into `t.TempDir()`, then run `moo slot_p02-int-bits.moo` (must exit 0) and a `main.moo` beside it that does `require("./slot_p02-int-bits")` and checks `encode`/`decode` on the goldens (pass the fixture bytes in with `mooBytes`).
  - Refusals (standalone): `decode` of probebits without its last byte (truncated final byte) returns `"past_end"`; probebits with one extra zero byte appended returns `"trailing_data"`; probebits with its last byte ORed with `0x04` (0x03 becomes 0x07: an unused padding bit set) returns `"nonzero_padding"`; `encode` of 512 into `bits(9)`, of 8589934592 into `bits(33)`, of 18446744073709551616 into a 64-bit field, and of a non-decimal string each return `"invalid_value"`.
- `TestSlot_Moo2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, and require decoding that copy with the ProbeBits widths to refuse (`"past_end"`), while the untouched golden decodes. Removing the exact-length check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC MOO CALL SURFACE).
- The referee copies `internal/codegen/moo2/runtime/slot_p02-int-bits.moo` alone into an empty directory beside its trusted driver. It requires `moo slot_p02-int-bits.moo` to exit 0, then loads the file with `require("./slot_p02-int-bits")` on `moo-v1.3.0`. The module must return the table `{ encode = encode, decode = decode }`; no other file of yours is present. Neither function may raise on the inputs below.
  - `decode(widths, raw)`: `widths` is a Moo array of one or more field widths (integers in 1..64, declaration order); `raw` is a byte string. On success it returns one value: an array of `#widths` canonical unsigned decimal strings (no sign, no leading zeros, `"0"` for zero), one per field. It returns the single string `"past_end"` when `#raw` is less than `CEIL8(sum of widths)`, `"trailing_data"` when it is more, and `"nonzero_padding"` when the length is exact and an unused bit of the final byte is set.
  - `encode(widths, values)`: `values` is an array of `#widths` strings, one per field. On success it returns two values, `(raw, bits)`: the packed bytes (`CEIL8(bits)` bytes, unused high bits zero) and `bits` = the sum of the widths as an integer. It returns the single string `"invalid_value"` when any value is not a non-empty string of ASCII decimal digits (leading zeros are allowed) or its value is 2^width or more (including anything at or above 2^64; 18446744073709551615 fits a 64-bit field). The referee always passes valid `widths`.

## PUBLIC TEXT

Integer bits: bits(N) carries N raw bits in [1,64] with wider-than-32 splitting low-32 first; bare intN/uintN ride exactly N raw bits; fields pack LSB-first in declaration order. Exhaustion mid-field, a trailing byte and nonzero padding refuse on read, and the write side refuses a value that does not fit its width.

## REPORT

When the slot is done, report the DONE-WHEN command exiting 0, confirm the foundation suite (`-skip TestSlot_`) is still green, and list the edited files in PATHS.
