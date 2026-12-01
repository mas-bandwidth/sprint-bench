---
language: c2
feature: floats and compressed floats
slot: p04-floats-compressed
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-7c5f4742-f152-4372-a695-0f08c5ccca2c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p04-floats-compressed.go, internal/codegen/c2/runtime/slot_p04-floats-compressed.h, internal/codegen/c2/slot_p04-floats-compressed_test.go, compiler/carries_c2_p04-floats-compressed.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit c8552ba62114ae951e3d9f789f5c688995c6f3bc, the clean-room C11 target `c2` under `//go:build schema_leg_c2`, package `internal/codegen/c2`. The slot's four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/c2/slot_p04-floats-compressed.go` registers `registerSlot("p04-floats-compressed", func() error { return unimplementedSlot("p04-floats-compressed") })`. A slot hook is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. `Generate` in `c2.go` (a shared file, not in PATHS) refuses every float field (`scalarOf` has no float case); this card does not change that. Make the hook return `nil`; nothing else in this file is required.
- `internal/codegen/c2/runtime/slot_p04-floats-compressed.h` is an empty include-guarded header (guard `C2_SLOT_P04_FLOATS_COMPRESSED_H`). It is embedded and emitted beside every unit, and every emitted unit header `#include`s it after `c2_runtime.h` and the other slot headers. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/c2/slot_p04-floats-compressed_test.go` holds `TestSlot_C2_P04FloatsCompressed` and `TestSlot_C2_P04FloatsCompressedNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_c2_p04-floats-compressed.go` is an empty `package compiler` file. Packet floats are not a compiler carry construct (the carry keys are table constructs), so leave it empty (a comment is fine).

## THE STANDARD

Read `docs/PORT-C2.md` ("THE WIRE CONTRACT", "THE RUNTIME", "THE SLOTS", "THE HARNESS"), docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §2.1 (bits_required), §2.4 (the `float32`/`float64` rows), §2.5 (compressed float, write), §3 (the reader and `END`), §3.4 (compressed float, read) and §6 (the byte oracle). Read expected bytes and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- float32/64: raw IEEE-754 bits; -0 and subnormals bit-exact; NaN and each infinity refused as `non_finite_float` on read (PACKET-WIRE-ALGORITHM §2.4 and §3.3 float rows). On the packet wire a float32 is 32 bits and a float64 is 64 bits (low 32 bits first), LSB-first, so a lone float is its little-endian bytes.
- Compressed: steps=ceil(clamp((max-min)/res,1,4294967040)); wire_bits=bits_required(0,steps). `delta = max - min` and `delta / res` are float32 operations on the float32 parameters.
- Write: value checked finite and in [min,max] BEFORE quantizing; scaled rounds to f32 before +0.5; integer=floor(scaled+0.5) clamped to steps (quantization clamp only). No FMA.
- Read: integer>steps refuses; value=(integer/steps)*delta in f32, then +min.
- Neither `c2run` nor the driver links `-lm`: compute `ceil`/`floor` yourself (all the operands are non-negative and below 2^33). Keep the two roundings as separate statements through a `volatile float` (or an equivalent store), so no compiler contracts them into one fused multiply-add.

## THE TASK

1. Runtime: `internal/codegen/c2/runtime/slot_p04-floats-compressed.h`. Use only `<stdint.h>`, `<stddef.h>` and `<string.h>` (for `memcpy` between `float` and its bits), never `c2_runtime.h` or `<math.h>`, because the trial driver compiles this header alone. It must compile clean under `cc -std=c11 -O1 -Wall -Werror`. Define every function `static inline`. The header lands in two translation units of every emitted program (`<unit>.c` and the test's `main.c`), so a non-static definition is a duplicate symbol at link time and breaks `TestFoundationOracle`. `static inline` is also not an unused-function warning. A later plain prototype `int p04_f32_decode(...);` (the trial driver's) refers to the same internal function (C11 §6.2.2), which is valid. Prefix every name (functions, types, macros) with `p04_` / `P04_`: the header shares every emitted translation unit with `c2_runtime.h` and the other slot headers. Provide:
   - a small LSB-first bit writer and reader over a byte buffer (your own names, `PUT_BITS`/`GET_BITS` of [1,32] bits and the `END` check), so the test can stream several compressed fields through one buffer;
   - your own helpers for the compressed path: steps and wire_bits from (min, max, resolution); quantize (value to integer: refuse a non-finite value and a value outside [min, max] before quantizing, then the two roundings and the integer clamp); reconstruct (integer to value: refuse integer > steps, then the two roundings);
   - the six functions of the trial contract below, with those exact signatures and return codes.
2. Test: `internal/codegen/c2/slot_p04-floats-compressed_test.go`. Use the package's `c2run(t, files, main)` from `foundation_test.go`. It writes `files` and `main.c` to a `t.TempDir()`, compiles every `.c` with `cc -std=c11 -O1 -Wall -Werror -I <dir>`, runs the binary with a 60-second timeout, and returns stdout and an error. Take the header from the package's `runtimeStub("p04-floats-compressed")` (the embedded copy), put it in `files["slot_p04-floats-compressed.h"]`, and write a C `main` that includes it. Use `readFixture(t, "compressed_probe.bin")` (it reads `testdata/wire/<name>`) and `cArray(name, data)` from `foundation_test.go` (it returns a `static const uint8_t name[len] = {...};` definition) to hand fixture bytes to C; read the `.bits` file the same way and parse the decimal. Assert what the program prints. Keep `t.Parallel()` and the build tag line `//go:build schema_leg_c2` at the top, and use no network or real time beyond `c2run`'s timeout.

Positive vectors:

- `testdata/wire/compressed_probe.bin` (3 bytes; `testdata/wire/compressed_probe.bits` holds `24`) is the `CompressedProbe` type in `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (steps 1000, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (steps 10000, 14 bits). Read the two integers LSB-first through one stream (boundary=1, offset=142), check the 24-bit count and `END`, reconstruct the two values (0.01f and about -4.858f), quantize those values again, and write the integers back: the bytes must equal the file. Quantizing min gives 0 and max gives steps for both fields.
- Raw floats, encode then decode, bit exact: float32 patterns 0x3f800000 (1.0), 0x007fffff (largest subnormal), 0x7f7fffff (largest finite); float64 patterns 0x8000000000000000 (-0), 0x0000000000000001 (smallest subnormal), 0x400921fb54442d18 (pi). Check the little-endian wire bytes and the bit counts (32 and 64).
- The classic serialize corpora are at `third_party/serialize.py/conformance/` (`float.txt`, `double.txt`, `compressed_float.txt`, among others). They are optional extra vectors: `STANDARD.md`, which their headers cite, is not in this tree, but each file's header comments describe its records (blank-line separated `operation`, `name`, `param`, `bytes`, `expect value|bits|refused <token>`, `consumed`, `writer` lines), and they are where the refusal tokens below are spelled. Their compressed-float records are reader vectors that expect the decoded float bits, not the integer.
- `bench_packet.bin` is not a vector for this card (its declaration is not in this tree and it needs slots that have not landed). This card does not generate code from a schema: the vectors exercise the slot's runtime codec directly.

Refusals (each must refuse with its code from the table in the trial contract, never clamp): float32 decode and encode of +Inf 0x7f800000, -Inf 0xff800000, a quiet NaN 0xffc00000 and a signalling NaN 0x7fa00000 (`non_finite_float`, code 6); float64 decode and encode of -Inf 0xfff0000000000000 and a NaN 0x7ff8000000000000 (code 6); a float32 decode of 3 bytes (`past_end`, code 1) and of 5 bytes (`trailing_data`, code 3); boundary integer 1001 = steps+1 on decode (`value_out_of_range`, code 4) and on encode (`invalid_value`, code 5); quantizing 10.5f (finite, above max) into boundary refuses before quantizing (`invalid_value`).

NegativeControl: copy `compressed_probe.bin` into `t.TempDir()`, set the copy's first ten bits (the boundary field) to 1001 = steps+1 (byte 0 becomes 0xe9 and the low two bits of byte 1 become 1, 1; the offset bits are unchanged), write it, read it back in, and require the boundary read to refuse with `value_out_of_range` (code 4). The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee copies only `internal/codegen/c2/runtime/slot_p04-floats-compressed.h` next to its own `driver.c`, which `#include "slot_p04-floats-compressed.h"` and then declares the prototypes below. It builds with `cc -std=c11 -O1 -Wall -Werror -o driver driver.c` and runs one request per process. The header must provide:
  - `int p04_f32_decode(const unsigned char *in, size_t n, uint32_t *ieee, int *bits);`
  - `int p04_f32_encode(uint32_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);`
  - `int p04_f64_decode(const unsigned char *in, size_t n, uint64_t *ieee, int *bits);`
  - `int p04_f64_encode(uint64_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);`
  - `int p04_compressed_decode(float min, float max, float resolution, const unsigned char *in, size_t n, uint32_t *integer, int *bits);`
  - `int p04_compressed_encode(float min, float max, float resolution, uint32_t integer, unsigned char *out, size_t cap, size_t *nout, int *bits);`
- Return codes. Every refusal is one code, and each code is exactly one refusal token of the specification. The driver prints `refuse <token>` for the code; any other nonzero code fails the case.

| code | token | the refusal | where BASE names the token |
|---|---|---|---|
| 0 | (none) | success | |
| 1 | `past_end` | a read past the packet end (exhaustion mid-field) | docs/PACKET-WIRE-ALGORITHM.md §1.1 `GET_BITS`; `expect refused past_end` in third_party/serialize.py/conformance/bits.txt |
| 2 | `nonzero_padding` | nonzero align padding, or nonzero unused bits in the final byte | PACKET-WIRE-ALGORITHM §1.2 `ALIGN_READ` and §3 `END`; third_party/serialize.py/conformance/align.txt |
| 3 | `trailing_data` | a whole byte or more left after the object | PACKET-WIRE-ALGORITHM §3 `END`; third_party/serialize.py/conformance/end.txt |
| 4 | `value_out_of_range` | read side: a decoded value, length or step above its declared range | PACKET-WIRE-ALGORITHM §3.2 and §3.4; third_party/serialize.py/conformance/compressed_float.txt and string.txt |
| 5 | `invalid_value` | write side: a value, length or step the declaration does not admit (also a bad parameter or a `cap` too small, which the referee never sends) | docs/SPEC.md §5.1 table, row 10 ("recommended name `invalid_value` on write") |
| 6 | `non_finite_float` | a NaN or an infinity, on read or write | PACKET-WIRE-ALGORITHM §2.4 and §3.3 float rows; third_party/serialize.py/conformance/float.txt |
| 7 | `embedded_nul` | a 0x00 among the used bytes of a `string` | PACKET-WIRE-ALGORITHM §3.6; third_party/serialize.py/conformance/string.txt |
| 8 | `invalid_utf8` | ill-formed UTF-8 in a `string` (Unicode Table 3-7) | PACKET-WIRE-ALGORITHM §3.6; third_party/serialize.py/conformance/string.txt |

  This card uses read-side `value_out_of_range` and write-side `invalid_value` for an off-range value.
- Codes 7 and 8 never apply to this slot.
- A parameter triple that does not compile (a non-finite parameter, `max <= min`, `resolution <= 0`, or `delta / resolution` outside [1, 4294967040]) is code 5 on every call that takes one; the referee never sends one.
- `in` is exactly `n` bytes (no slack). `ieee` is the raw IEEE-754 bit pattern as an integer (0x3f800000 is 1.0f).
- `p04_f32_decode` requires `n == 4` (fewer bytes is 1, more is 3), reads the 32 bits little-endian, refuses an exponent of all ones (NaN or infinity, code 6), sets `*ieee` and `*bits = 32`. `p04_f64_decode` is the same with `n == 8` and 64 bits. The encoders refuse an all-ones exponent (code 6) and a `cap` too small (5), write the little-endian bytes, and set `*nout` (4 or 8) and `*bits` (32 or 64).
- `p04_compressed_decode` computes steps and wire_bits from the float32 triple, refuses `n * 8 < wire_bits` (1), reads the `wire_bits`-bit integer LSB-first, refuses `integer > steps` (4), then runs `END` over the rest (a whole byte left is 3, a nonzero padding bit is 2), and sets `*integer` and `*bits = wire_bits`. The integer check comes before `END`.
- `p04_compressed_encode` refuses `integer > steps` (5), writes the integer in `wire_bits` bits LSB-first with zero padding, and sets `*nout = (wire_bits + 7) / 8` and `*bits = wire_bits`.
- The driver parses MIN, MAX and RESOLUTION with `strtof` (for example `"-5"`, `"5"`, `"0.001"`), so the parameters arrive as the nearest float32 values.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`p04_compressed_decode` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
