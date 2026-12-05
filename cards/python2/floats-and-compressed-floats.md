---
language: python2
feature: floats and compressed floats
slot: p04-floats-compressed
base: 711a162d8021ad1486f554f8e95c0af52dabac31
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-6702d679-2da9-4fa2-800b-4b7ee5bf37a7
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 36d84620e33fef8699e614784bee0d6c62e491054e005ddc900739ee06079007
---
tier: pro
BASE: 711a162d8021ad1486f554f8e95c0af52dabac31
PATHS: internal/codegen/python2/slot_p04-floats-compressed.go, internal/codegen/python2/runtime/slot_p04-floats-compressed.py, internal/codegen/python2/slot_p04-floats-compressed_test.go, compiler/carries_python2_p04-floats-compressed.go
NEEDS: none
TEST: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/python2/
DONE-WHEN: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/python2/
TAGS: lang=python2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=711a162d8021ad1486f554f8e95c0af52dabac31

# python2-p04-floats-compressed

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `python2` target is a Go generator under `internal/codegen/python2` (behind the build tag `schema_leg_python2`) with pre-wired slot stubs. This card fills the `p04-floats-compressed` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `float32`, `float64` and compressed `float32 | min, max, resolution` rows) and `docs/PACKET-WIRE-ALGORITHM.md` §2.4 (`float32`/`float64` rows), §2.5 (compressed float write), §3.3, §3.4 (compressed float read) and §3 (`END`); the oracle rules are §6.

- `float32`/`float64`: the raw IEEE-754 bit pattern of a finite value, 32 or 64 bits, little-endian on the wire (`float64` low 32 bits first, which is the same thing). `-0` and subnormals stay bit exact. A NaN (any sign or payload) or either infinity is refused as `non_finite_float`, on read by testing the raw bits (exponent field all ones) and on write.
- Compressed, all arithmetic in IEEE float32 (round every step to float32; Python floats are doubles, so round through `struct.pack("<f", x)`/`struct.unpack`): `delta = f32(max) - f32(min)`, `values = delta / f32(res)`, clamp `values` to [1, 4294967040], `steps = ceil(values)`, `wire_bits = bits_required(0, steps)` (= `steps.bit_length()`).
- Compressed write: check the value is finite and in [min, max] BEFORE quantizing (else refuse); `normalized = (value - min) / delta`; `scaled = normalized * steps`, rounded to float32 BEFORE adding 0.5; `integer = floor(scaled + 0.5)`; if `integer > steps` then `integer = steps` (the quantization clamp only); write `integer` in `wire_bits` bits. Two roundings, never one fused multiply-add.
- Compressed read: `integer` in `wire_bits` bits; `integer > steps` refuses; `normalized = integer / f32(steps)`, `scaled = normalized * delta` rounded to float32, `value = scaled + min` rounded to float32; a value that is not finite refuses as `non_finite_float` (note that `struct.pack("<f", x)` raises `OverflowError` for a finite double beyond the float32 range rather than returning an infinity).
- A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes, the final byte's unused high bits must be zero, and no whole byte may follow the last field.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/python2/python2.go` (a shared file, outside PATHS) refuses every `float32`/`float64` field in `refuseField`, and the slot hook takes no `ir.Unit`, so this card cannot make `schema generate --lang python2` emit a float field. Do not try, and do not edit `python2.go`. The generated `write_<name>`/`read_<name>` API that `docs/PORT-PYTHON2.md` describes is therefore not part of this card. `Generate` does copy every `runtime/slot_*.py` file into each emitted unit beside `_schema_runtime.py`, so the runtime file is what this card delivers. The plain-float helpers `encode_f32`/`decode_f32`/`encode_f64`/`decode_f64` in `internal/codegen/python2/runtime.py` are the foundation's; the slot file may not import them (see below), so it carries its own.

## THE TASK

- `internal/codegen/python2/runtime/slot_p04-floats-compressed.py`: the float and compressed-float codec, with the trial functions below. The referee loads this one file by path (`importlib` `SourceFileLoader`) with nothing beside it, so it must use the Python standard library only (`struct`, `math`) and must not import `_schema_runtime`. It must also still run cleanly as a script (`TestRuntimeSlotStubs` in `runtime_stubs_test.go` runs every slot file with `python3 <file>` and requires exactly 36 slot files, so add no new file under `runtime/`).
- `internal/codegen/python2/slot_p04-floats-compressed.go` registers `Slot{Name: "p04-floats-compressed", Hook: func() error}`. Nothing calls a slot hook at this base, so return `nil` from it (the slot is implemented by its runtime); keep the `registerSlot` call.
- `compiler/carries_python2_p04-floats-compressed.go`: leave it without a registration (it is a `package compiler` file with only its build tag). Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/python2/slot_p04-floats-compressed_test.go`: replace both failing stubs. Use `python2run(t, files, main)` from `foundation_test.go` with `files` holding `_schema_runtime.py` (`runtimeFile()` or `Runtime()`), this slot's runtime file (read it from `slotRuntimeSources()["slot_p04-floats-compressed.py"]`) and the fixtures. `readWire(t, "compressed_probe.bin")` reads under `testdata/wire/`; read the corpus files with `os.ReadFile(filepath.Join("..", "..", "..", "third_party", "serialize.py", "conformance", "float.txt"))` (the test runs in `internal/codegen/python2`). The runtime file name has a hyphen, so `main.py` must load it with `importlib.machinery.SourceFileLoader`, not `import`. `python2run` fails the test on a nonzero exit, so print a marker and assert it in Go.

The two tests are `TestSlot_Python2_P04FloatsCompressed` and `TestSlot_Python2_P04FloatsCompressedNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Read every fixture from the repository at test time; never hard-code fixture bytes in the runtime or the test.

- `testdata/wire/compressed_probe.bin` (3 bytes; `testdata/wire/compressed_probe.bits` holds `24`) is the `CompressedProbe` type of `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (1000 steps, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (10000 steps, 14 bits), LSB-first. Its integers are boundary=1 and offset=142; they decode to float32 bit patterns `0x3C23D70B` and `0xC09B74BC`; quantizing those two values gives back 1 and 142, and writing the integers reproduces the 3 bytes and 24 bits. Assert the integers, the bit patterns, the bit count and the bytes.
- `third_party/serialize.py/conformance/float.txt`, `double.txt` and `compressed_float.txt` (`docs/PACKET-WIRE-ALGORITHM.md` §6 row 4). Records are separated by blank lines; `#` lines are comments; each record has `operation`, `name`, optional `param <key> = <value>` lines (`min`, `max`, `res` for `compressed_float`), `bytes` (space-separated uppercase hex pairs, possibly empty), then `expect bits = 0x<hex>` (the decoded IEEE-754 pattern; for `compressed_float` the dequantized float32 pattern) or `expect refused <reason>`, and for accepted records `consumed <bits>`. Some `compressed_float` records also carry `writer_input bits = 0x<float32 pattern>`: quantizing that value must give the integer that the record's `bytes` encode. Run every record whose `operation` is `float`, `double` or `compressed_float` (skip `operation sequence` records) as a whole packet: accepted records must decode to exactly the expected bits and consumed count and re-encode to the same bytes; refused records must refuse with the record's own token (`non_finite_float`, `value_out_of_range`, `past_end`; the one `compressed_float` record expecting `non_finite_float` decodes an in-range integer whose dequantized value overflows float32 and must refuse in `dequantize`).

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Python2_P04FloatsCompressed` must also prove these refusals through the same codec:
- NaN bits: float32 `0x7FC00000` refuses as `non_finite_float` on decode and on encode;
- +Inf bits: float32 `0x7F800000` and float64 `0x7FF0000000000000` refuse on decode and on encode;
- compressed integer steps+1: for `min = 0, max = 10, resolution = 0.01` the integer 1001 refuses as `value_out_of_range` on decode (bytes `e903`) and on encode;
- an off-range finite write: quantizing 10.5 (float32 `0x41280000`) for `min = 0, max = 10, resolution = 0.01` refuses as `value_out_of_range`, as does a NaN value.

`TestSlot_Python2_P04FloatsCompressedNegativeControl`: copy `compressed_probe.bin` into `t.TempDir()`, overwrite the copy's first field with integer steps+1 (1001 in the low 10 bits, keeping the other bits), and require the read of that copy to refuse at `boundary`, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the spec's own token, as `docs/SPEC.md` and the conformance corpus at BASE spell it. This card uses `value_out_of_range` both for a compressed integer above `steps` (read and step-index write) and for an off-range or non-finite value handed to `quantize`:
- `past_end` (reading past the packet end; `third_party/serialize.py/conformance/end.txt:153`, `bits.txt:154`)
- `nonzero_padding` (nonzero unused bits in the final byte or in alignment padding; `end.txt:66`, `align.txt:86`)
- `trailing_data` (a whole byte left after the object; `end.txt:39`)
- `value_out_of_range` (`compressed_float.txt:110`)
- `non_finite_float` (`docs/SPEC.md` §4.3, `float.txt:10`)

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)
The referee runs `python3 -B driver.py <path to slot_p04-floats-compressed.py> ...` under Python 3.11 or newer, one request per process, and calls these module-level functions. `width` is 32 or 64; `lo`, `hi`, `res` are Python `float`s (the nearest double to the declared decimal, e.g. `float("0.1")`); the codec rounds each to float32 itself.
- `decode_float(width: int, raw_bytes: bytes)` returns `("ok", ieee_bits_int)` (the raw pattern as an unsigned `int`), or `("past_end",)` if `len(raw_bytes) < width // 8`, or `("trailing_data",)` if it is longer, or `("non_finite_float",)` for a NaN or an infinity.
- `encode_float(width: int, ieee_bits_int: int)` returns `("ok", lowercase_hex_str, width)` with the little-endian wire bytes, or `("non_finite_float",)` for a NaN or an infinity.
- `decode_compressed(lo: float, hi: float, res: float, raw_bytes: bytes)` returns `("ok", integer, wire_bits)`, or a one-element tuple holding the matching wire token: `past_end` if the input is shorter than the packet, `trailing_data` if it is longer, `nonzero_padding` if the unused high bits of the final byte are not zero, or `("value_out_of_range",)` if `integer > steps`.
- `encode_compressed(lo: float, hi: float, res: float, integer: int)` (a non-negative step index) returns `("ok", lowercase_hex_str, wire_bits)` with the whole packet, or `("value_out_of_range",)` if `integer > steps`.
Also provide, for the test (the referee does not call them): `quantize(lo, hi, res, value_bits)` taking a float32 bit pattern and returning `("ok", integer)` or `("value_out_of_range",)` for a non-finite or off-range value; and `dequantize(lo, hi, res, integer)` returning `("ok", float32_bits_int)`, `("value_out_of_range",)` or `("non_finite_float",)`.
Return exactly these tuples (Python `int`, never `bool`) and never raise: an exception, a missing function or any other return shape is a failed case. Worked example: for `0, 10, 0.01` steps is 1000 and wire_bits 10; integer 500 is the packet `f401`, and 1001 refuses.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`decode_compressed` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Describe the technical change only: the float and compressed-float codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
