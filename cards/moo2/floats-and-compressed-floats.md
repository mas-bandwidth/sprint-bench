---
language: moo2
feature: floats and compressed floats
slot: p04-floats-compressed
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-23f6443a-6282-404d-8393-066b727332d7
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p04-floats-compressed.go, internal/codegen/moo2/runtime/slot_p04-floats-compressed.moo, internal/codegen/moo2/slot_p04-floats-compressed_test.go, compiler/carries_moo2_p04-floats-compressed.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

# moo2-p04-floats-compressed

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above: the `moo2` code generation target, registered as `--lang moo2` behind `//go:build schema_leg_moo2` (compiler/target_moo2.go). It emits Moo 1.3.0 scripts from `internal/codegen/moo2` (docs/PORT-MOO2.md). Moo 1.3.0 is specified under `docs/lang/moo/` (README.md, DESIGN.md, DETERMINISM.md, PATCHES.md); read those pages before writing Moo. A Moo `number` is Q48.16 fixed point: integers below 2^47 are exact, and arithmetic saturates instead of wrapping, so a 64-bit value must be held as two 32-bit halves `(lo, hi)` (value = lo + hi * 2^32, as the foundation does) or as a decimal string, never as one number: `tonumber` and decimal literals round to Q48.16, so a 20-digit decimal string must be converted digit by digit over the two halves (multiply-by-10-and-add with a carry out of the low half; repeated division by 10 for the way back), and nothing in the foundation does this for you. `bit32` supplies 32-bit bitwise operations on integer-valued numbers (results in 0..2^32-1); `//` is floor division. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/moo2/slot_p04-floats-compressed.go` registers `registerSlot("p04-floats-compressed", func() error { return unimplementedSlot("p04-floats-compressed") })`. Nothing at base calls the registered hook. `Generate` (in the shared `internal/codegen/moo2/moo2.go`, outside PATHS) refuses every float field in `classify` (a `float32`/`float64` field is "not ported yet"); this card cannot change that and does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/moo2/runtime/slot_p04-floats-compressed.moo` is used in two ways, and must work in both:
  1. `runtimeSource` (`internal/codegen/moo2/runtime.go`) concatenates `runtime.moo` and every `runtime/slot_*.moo` (in file-name order: other slot stubs come before and after this one), then the generated sources and the test driver, into ONE chunk. In that chunk `Moo2` is the runtime's top-level local table. A top-level `return` here would end the chunk's syntax and break every moo2 test, and a top-level `local` here shares the chunk's scope with every other slot file, so keep your helpers inside a function (or `do ... end`) and give any top-level name a slot prefix (for example `local P04 = (function() ... return { encode = encode, decode = decode } end)()`).
  2. The trial driver loads the same file on its own (contract below), where `Moo2` is nil and no foundation function exists.
  So the module must be self-contained (its own bit packing over Moo's standard library) and must guard the two uses on `Moo2`, for example `if Moo2 ~= nil then Moo2.p04_floats_compressed = P04 else return P04 end` (a `return` inside a block is legal anywhere; `Moo2.p04_floats_compressed` is a free name, nothing at base uses it). The base stub's unguarded `function Moo2.slot_p04_floats_compressed()` would fail standalone; replace it. The foundation suite (`go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`) must stay green.
- Foundation runtime (`internal/codegen/moo2/runtime.moo`, for reference: the packet stream as the foundation writes it): `Moo2.writer_new(maxbytes)`, `Moo2.put_value(w, lo, hi, n)` (n in 1..64; low 32-bit group first), `Moo2.finish(w)` returns `(bytes, bits_written)`; `Moo2.reader_new(data, num_bytes)`, `Moo2.get_value(r, n)` returns `(lo, hi)`, `r.bits_read`, `Moo2.end_read(r)` (packet end: a whole trailing byte or nonzero unused bits refuse). These exist only in the chunk, not standalone.
- `compiler/carries_moo2_p04-floats-compressed.go` stays as it is.
- `internal/codegen/moo2/foundation_test.go` (same package and build tag) provides `moo2run(t, generated, driver)` and `mustPass(t, generated, driver)` (runs runtime + generated + driver as one chunk under `moo`; `mustPass` requires exit 0 and `PASS` on stdout), `mooBinary(t)`, `mooBytes(b)` (a Moo string literal of raw bytes) and `readFixture(t, rel)` (a path relative to the repository root). `slotRuntimeFS` (runtime.go) embeds `runtime/*.moo`.

## THE STANDARD

docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §0 (bit order), §2.1 (bits_required), §2.4 (WRITE_SCALAR rows `float32`, `float64`), §2.5 (compressed float, write), §3 (READ_PACKET and END, at the top of §3), §3.3 (`float32`/`float64` rows) and §3.4 (compressed float, read):

- `float32`/`float64` ride their IEEE-754 bit pattern as 32/64 raw bits (little-endian bytes on the wire; `float64` low dword first). `-0` and subnormals are bit exact. A NaN or an infinity (exponent bits all ones) refuses as `non_finite_float`, on read and on write. Moo has no float type: hold a float as its bit pattern (for example a hex string or two 32-bit halves), never as a Moo number.
- Compressed `float32 | min, max, resolution`: the schema facts are float32 arithmetic, every operation IEEE-754 binary32 round-to-nearest-even:
  `delta := float32(max) - float32(min)`; `values := clamp(delta / float32(res), 1, 4294967040)`; `steps := ceil(values)`; `wire_bits := bits_required(0, steps)` (= the bit length of `steps`). The standalone runtime applies the `[1, 4294967040]` clamp on `values` as a runtime fold, as the conformance corpus pins (the SPEC §4.6 / PACKET-WIRE §2.5 compile-time refusal belongs to the compiler, not this card). Here `float32(x)` is the decimal string correctly rounded to binary32. Moo's number cannot do this: a Moo literal or `tonumber("0.1")` rounds to Q48.16 (`0.1` reads as 6554/65536), which gives wrong steps (for `0`, `10`, `0.01` it gives 1001, not 1000). Emulate binary32 in exact integer arithmetic instead: a finite binary32 is `sign * m * 2^e` with a 24-bit significand `m` (2^23 <= m < 2^24 for a normal value); round a decimal `D / 10^k` (or a quotient of two significands) by multi-limb / scaled integer arithmetic taking 24 significant bits plus a guard bit and a sticky bit, ties to even (note that `compressed_float.txt:438` passes 32-to-39-digit decimal integers up to `FLT_MAX` = `340282346638528859811704183484516925440`, so do not parse `D` into a single Q48.16 Moo number).
- The step integer rides `wire_bits` raw bits, LSB-first. Read: `integer := GET_BITS(r, wire_bits)`; `integer > steps` refuses (`value_out_of_range`); reject, never clamp. PACKET-WIRE §2.5 clamps a quantizer's own output (`if integer > steps: integer := steps`); `compressed_encode` takes a step index directly (not a quantizer output), and this contract refuses `step > steps` as `invalid_value` (choosing SPEC §5.1 row 10's write-side name; the spec itself does not spell a step-index refusal).
- Read order for one field as a whole packet: too few bytes for the field refuses `past_end`; then the step check; then END (a whole trailing byte refuses `trailing_data`, checked first; nonzero unused bits in the final byte refuse `nonzero_padding`). A float field is the same: fewer than 4 (8) bytes is `past_end`, more is `trailing_data`; the finite check runs on the bits after they are read, before END.
- Refusal names. The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` END writes a bare REFUSE, and SPEC §5.1 row 10's read-side `out_of_range` is not accepted. Every refusal this card returns is a single string value (no second return value), one of:
  - `past_end`: a read past the packet end (`third_party/serialize.py/conformance/end.txt` line 153, `third_party/serialize.py/conformance/bits.txt` line 154);
  - `trailing_data`: a whole byte or more left after the object, checked before the final byte's padding (`third_party/serialize.py/conformance/end.txt` lines 11 and 178);
  - `nonzero_padding`: a set unused bit in the final byte (`third_party/serialize.py/conformance/end.txt` line 14) or in an ALIGN's padding (`third_party/serialize.py/conformance/align.txt` line 86, `third_party/serialize.py/conformance/string.txt` line 137);
  - `value_out_of_range` (read side): a decoded value above its declared range (`third_party/serialize.py/conformance/string.txt` line 121, `third_party/serialize.py/conformance/compressed_float.txt` line 110);
  - `invalid_value` (write side): a caller value the declaration does not admit (docs/SPEC.md §5.1, the writer table's row 10 names `invalid_value` as the recommended write-side name; this card uses it for every write-side range refusal);
  - `non_finite_float`: a NaN or an infinity (docs/SPEC.md §4.3, the `float32` row; `third_party/serialize.py/conformance/float.txt` line 122);

- Never hardcode fixture bytes in the runtime or the test (read them with `readFixture`). Keep the runtime byte-deterministic and off any host float.

## THE TASK

Vectors:

- `testdata/wire/compressed_probe.bin` (3 bytes; `testdata/wire/compressed_probe.bits` holds `24`) is the golden of `CompressedProbe` in `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (steps 1000, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (steps 10000, 14 bits), LSB-first. Its step integers are boundary = 1 and offset = 142. In chunk mode, read it field by field over the foundation reader (`Moo2.reader_new`, `Moo2.get_bits`, `r.bits_read`, `Moo2.end_read`) with your steps and wire bits, assert both integers, the 24 bits and the packet end, then write them back (`Moo2.writer_new`, `Moo2.put_bits`, `Moo2.finish`) and require the same 3 bytes and 24 bits.
- `compressed_steps` (contract below) must give: (`"0"`, `"10"`, `"0.01"`) -> 1000, 10; (`"-5"`, `"5"`, `"0.001"`) -> 10000, 14; (`"0"`, `"1"`, `"0.01"`) -> 100, 7; (`"-180"`, `"180"`, `"0.01"`) -> 36000, 16; (`"-1"`, `"0.7"`, `"0.01"`) -> 171, 8 (exact decimal arithmetic would give 170: float32(0.7) - float32(-1) rounds to 1.70000005 and the quotient to 170.000015).
- Floats (standalone): `float_decode("float32", "\x00\x00\x80\x3f")` returns `"3f800000"` and `float_encode` maps it back to those 4 bytes and 32; `"\x00\x00\x00\x00\x00\x00\x00\x80"` as float64 returns `"8000000000000000"` (-0); the float32 subnormal pattern `"00000002"` and the float64 pattern `"3fd5555555555555"` round-trip bit exact.
- Refusals (standalone): float32 patterns `"7f800000"` (+Inf) and `"7fc00001"` (NaN), float64 `"fff0000000000000"` (-Inf) and `"7ff8000000000001"` (NaN) return `"non_finite_float"` on encode, and their wire bytes return it on decode; a float32 decode of 3 bytes returns `"past_end"` and of 5 bytes `"trailing_data"`; for (`"0"`, `"10"`, `"0.01"`) the step `"1001"` refuses `"invalid_value"` on encode, the 2-byte wire of 1001 (`"\xe9\x03"`) refuses `"value_out_of_range"` on decode, 1000 round-trips, and its wire with a padding bit set (`"\xe8\x07"`) returns `"nonzero_padding"` and with a trailing zero byte `"trailing_data"`.

Tests, in `internal/codegen/moo2/slot_p04-floats-compressed_test.go` (at base it holds the two test functions below, each a `t.Fatalf` stub; replace their bodies). Every Moo driver raises `error(...)` on a mismatch and prints a line containing `PASS` at the end:

- `TestSlot_Moo2_P04FloatsCompressed`:
  - With `mustPass(t, nil, driver)`, run the chunk-mode checks below against your runtime as it is published in the chunk (the same table the standalone file returns, for example `Moo2.p04_floats_compressed`, with the same functions and return conventions as the contract below).
  - Load the standalone file exactly as the trial driver does: write it from `slotRuntimeFS` into `t.TempDir()`, then run `moo slot_p04-floats-compressed.moo` (must exit 0) and a `main.moo` beside it that does `require("./slot_p04-floats-compressed")` and runs the vectors and refusals below through the contract functions (pass fixture bytes in with `mooBytes`).
- `TestSlot_Moo2_P04FloatsCompressedNegativeControl`: copy `compressed_probe.bin` into `t.TempDir()`, overwrite its first field with step 1001 (steps + 1: set the low 10 bits of the copy to 1001, keeping the other bits), and require reading that copy to refuse (a `Moo2.REFUSED` error raised by your read, or `"value_out_of_range"` from `compressed_decode` given the copy's first 2 bytes with the top 6 bits cleared), while the untouched golden reads. Removing the step check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC MOO CALL SURFACE).
- The referee copies `internal/codegen/moo2/runtime/slot_p04-floats-compressed.moo` alone into an empty directory beside its trusted driver. It requires `moo slot_p04-floats-compressed.moo` to exit 0, then loads the file with `require("./slot_p04-floats-compressed")` on `moo-v1.3.0`. The module must return a table with the functions below; no other file of yours is present. No function may raise on the inputs below.
  - `float_decode(layout, raw)`: `layout` is `"float32"` or `"float64"`, `raw` the wire bytes. On success returns one value: the IEEE-754 pattern as lowercase big-endian hex (8 or 16 digits). Returns `"past_end"` when `#raw` is less than 4 (float32) or 8 (float64), `"trailing_data"` when it is more, and `"non_finite_float"` for a NaN or an infinity.
  - `float_encode(layout, pattern)`: `pattern` is 8 (float32) or 16 (float64) lowercase hex digits, big-endian. On success returns two values, `(raw, bits)`: the little-endian wire bytes and 32 or 64. Returns `"non_finite_float"` for a NaN or an infinity.
  - `compressed_steps(min, max, res)`: the three decimal strings; returns two integers `(steps, wire_bits)` as defined above.
  - `compressed_decode(min, max, res, raw)`: on success returns two values, `(step, bits)`: the step integer as a canonical decimal string and `wire_bits`. Refusals (single string, in read order): `"past_end"`, `"value_out_of_range"`, then `"trailing_data"` or `"nonzero_padding"`, as in THE STANDARD.
  - `compressed_encode(min, max, res, step)`: `step` is a canonical decimal string (no sign, no leading zeros). On success returns `(raw, bits)`: `CEIL8(wire_bits)` bytes, unused high bits zero, and `wire_bits`. Returns `"invalid_value"` when the step is above `steps` (whatever its length).
  - `min`, `max`, `res` are decimal strings `-?digits(.digits)?` with `min < max` and `res > 0` (up to 39 digits for `FLT_MAX` in `compressed_float.txt:438`); apply the `[1, 4294967040]` runtime fold clamp to `values`.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`compressed_decode` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Floats ride their raw IEEE-754 bits, -0 and subnormals bit-exact; a NaN or an infinity is refused as non_finite_float. Compressed floats fold steps and wire bits from the schema triple in float32 arithmetic and refuse a step integer above steps, on read and on write.

## REPORT

When the slot is done, report the DONE-WHEN command exiting 0, confirm the foundation suite (`-skip TestSlot_`) is still green, and list the edited files in PATHS.
