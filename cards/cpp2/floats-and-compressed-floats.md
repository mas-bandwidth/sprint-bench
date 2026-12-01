---
language: cpp2
feature: floats and compressed floats
slot: p04-floats-compressed
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-23cc4e8a-792c-44a9-a9b5-6b89b2adbac1
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p04-floats-compressed.go, internal/codegen/cpp2/runtime/slot_p04-floats-compressed.hpp, internal/codegen/cpp2/slot_p04-floats-compressed_test.go, compiler/carries_cpp2_p04-floats-compressed.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

# p04-floats-compressed

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69, the clean-room C++20 target `cpp2` (`docs/PORT-CPP2.md`) under `//go:build schema_leg_cpp2`, package `internal/codegen/cpp2`. The four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/cpp2/slot_p04-floats-compressed.go` calls `registerSlot("p04-floats-compressed", unimplementedSlot("p04-floats-compressed"))`. A `slotHook` is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. `emitFieldCode` in `cpp2.go` (a shared file outside PATHS) refuses a `float32`/`float64` field as a named follow-on, and this card does not change that: `Generate` cannot be used for a float schema here, so the vectors exercise the slot's runtime codec directly. Make the hook return `nil` (for example `registerSlot("p04-floats-compressed", func() error { return nil })`); nothing else in this file is required.
- `internal/codegen/cpp2/runtime/slot_p04-floats-compressed.hpp` is an empty header (`#pragma once` and comments). It is embedded (`runtimeSlotHeaders` in `foundation_test.go` embeds `runtime/*.hpp`), `cpp2_runtime.hpp` `#include`s it at global scope after namespace `cpp2rt` closes, beside the 35 other slot headers, and the foundation oracle compiles it. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/cpp2/slot_p04-floats-compressed_test.go` holds `TestSlot_Cpp2_P04FloatsCompressed` and `TestSlot_Cpp2_P04FloatsCompressedNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_cpp2_p04-floats-compressed.go` is an empty `package compiler` file (build tag `schema_leg_cpp2`). Packet floats are not a table construct of the carries gate, and `Generate` still refuses them, so leave it without a `registerCarried` call (a comment is fine).

## THE STANDARD

Read `docs/PORT-CPP2.md` ("THE RUNTIME", "THE SLOTS", "THE HARNESS"), `docs/SPEC.md` §4.3, and `docs/PACKET-WIRE-ALGORITHM.md` §0, §1.1, §1.4, §2.1 (bits_required), the `float32`/`float64` rows of §2.4 and §3.3, §2.5 (compressed write), §3 (READ_PACKET and END), §3.4 (compressed read) and §6. Read expected bytes, bit patterns and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- `float32`/`float64`: the raw IEEE-754 bit pattern as 32 bits / 64 bits (low 32-bit group first), so on an aligned stream the bytes are the pattern little-endian. `-0` and subnormals stay bit exact. An all-ones exponent field (NaN with any payload or sign, either infinity) refuses as `non_finite_float`; test the raw bits, never a float compare.
- Compressed float, constants in float32 arithmetic: `delta = float32(max) - float32(min)`, `values = delta / float32(res)`, clamp `values` to [1, 4294967040], `steps = ceil(values)` (uint32), `wire_bits = bits_required(0, steps)` (§2.1: `bitlen(steps)`).
- Compressed read: `integer = GET_BITS(wire_bits)`; `integer > steps` refuses; `normalized = integer / float32(steps)`, `scaled = normalized * delta` rounded to float32 BEFORE `min` is added, `value = scaled + min` (every step float32, never widened to double, never a fused multiply-add). A decoded value that is not finite refuses as `non_finite_float`.
- Compressed write: the value must be finite and in [min, max] (refuse it otherwise; this target refuses, it does not assert), `normalized = (value - min) / delta`, `scaled = normalized * steps` rounded to float32, `integer = floor(scaled + 0.5)`, then `integer = steps` if it exceeds `steps`. Keep the float32 roundings explicit (for example through a `volatile float`), never contract them.

## THE TASK

1. Runtime: `internal/codegen/cpp2/runtime/slot_p04-floats-compressed.hpp`. Use only standard headers such as `<cstdint>`, `<cstddef>`, `<cstring>` and `<cmath>`, never `cpp2_runtime.hpp`, because the trial driver compiles this header alone and `cpp2_runtime.hpp` already includes it. It must compile clean under `c++ -std=c++20 -O1 -Wall -Werror`, alone and inside `cpp2_runtime.hpp` beside the other slot headers. Keep helper names out of the global namespace (for example `namespace p04 { ... }`; `cpp2rt` and the other slots' names are taken). Define the six `p04_*` functions of the trial contract at global scope as `extern "C" inline`: `inline` keeps them legal when `cpp2_runtime.hpp` lands in more than one translation unit, and the trial driver's own `extern "C"` declarations redeclare the same functions. Provide:
   - a small LSB-first bit writer and reader over a byte buffer (your own names, built on a [1,32] `PUT_BITS`/`GET_BITS` primitive, values wider than 32 bits low group first), with float32, float64 and compressed-float field reads and writes, so the test can read a single field from a stream without the packet END check;
   - the compressed constants (`steps`, `wire_bits`), the compressed decode to a float32 value, and the quantizing write of a float32 value;
   - the six `p04_*` functions with the exact signatures in the trial contract below, built on those helpers.
2. Test: `internal/codegen/cpp2/slot_p04-floats-compressed_test.go`. Use the package's `cpp2run(t, dir, binArgs...)` from `foundation_test.go`. It compiles `dir/main.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -I dir`, runs the binary with `binArgs` and a 60-second timeout, and fails the test on a nonzero exit. In a `t.TempDir()`, write the header (read it from `runtimeSlotHeaders` at `runtime/slot_p04-floats-compressed.hpp`) and a `main.cpp` that includes it, reads the fixture paths it gets as arguments, and exits nonzero on any failed check. The package directory is the test's working directory, so the fixtures are at `../../../testdata/wire/` and `../../../third_party/serialize.py/conformance/`. Keep `t.Parallel()`, and use no network or real time beyond `cpp2run`'s timeout.

Positive vectors:
- `testdata/wire/compressed_probe.bin` (3 bytes; `testdata/wire/compressed_probe.bits` holds `24`) is the golden of `CompressedProbe` in `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (steps 1000, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (steps 10000, 14 bits). Read both compressed fields from one stream and then END: the integers are 1 and 142 and 24 bits are consumed. Write the integers 1 and 142 back through your writer and compare the 3 bytes and the bit count, and check `p04_encode_compressed` gives the bytes of a one-field packet for each declaration.
- The classic serialize corpora in `third_party/serialize.py/conformance/` (`docs/PACKET-WIRE-ALGORITHM.md` §6 row 4). Each file is records separated by blank lines; `#` lines are comments. A record has `operation <op>`, `name <name>`, zero or more `param <key> = <value>` lines, `bytes <hex byte pairs, space separated, uppercase, possibly none>`, then `expect bits = 0x<hex>` or `expect refused <reason>`, then (for accepted records) `consumed <bits>` and optionally `writer canonical`. A record is one field read from the start of the stream, not a packet: bits after `consumed` belong to whatever reads next and are never checked. Run every record of:
  - `float.txt` with `operation float` (skip its two `operation sequence` records) and `double.txt` (`operation double`): read the field; an `expect bits` record must accept with exactly that bit pattern and `consumed`; `expect refused non_finite_float` must refuse as non-finite; `expect refused past_end` must refuse for exhaustion. For an accepted record marked `writer canonical`, write the pattern back and compare the bytes.
  - `compressed_float.txt` (`operation compressed_float`, params `min`, `max`, `res` as decimal text: convert each with `strtof`): read the compressed field and decode it to its float32 value; an `expect bits` record must accept with that value's bit pattern and `consumed` equal to `wire_bits`; `expect refused value_out_of_range` is an integer above `steps`; `expect refused past_end` is exhaustion; `expect refused non_finite_float` is a decode that rounds to infinity. For an accepted record marked `writer canonical`, write the integer you read back through your writer and compare the bytes.

Refusals (each must refuse): `p04_decode_float32` and `p04_decode_float64` of a NaN pattern and of an infinity pattern; `p04_encode_float32` and `p04_encode_float64` of a NaN and an infinity pattern; the compressed integer `steps + 1` on decode and on encode; a finite value off its range on the quantizing write (for example 10.5 over [0, 10] at 0.01); a float32 decode of 3 bytes and of 5 bytes.

NegativeControl: copy `compressed_probe.bin` into `t.TempDir()`, overwrite its `boundary` field in the copy with the integer `steps + 1` = 1001 (keep the `offset` bits), pass the copy to the program, and require the read to refuse the field (an integer above `steps`). The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee builds its own `driver.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -DP03_HEADER_INCLUDED -include slot_p04-floats-compressed.hpp` (the macro is inert for this slot), using only `internal/codegen/cpp2/runtime/slot_p04-floats-compressed.hpp` from your tree. The driver declares the six functions below with `extern "C"` and runs one observation per process. The header must provide exactly:
  - `extern "C" int p04_decode_float32(const unsigned char *in, size_t n, uint32_t *ieee, int *bits);`
  - `extern "C" int p04_encode_float32(uint32_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);`
  - `extern "C" int p04_decode_float64(const unsigned char *in, size_t n, uint64_t *ieee, int *bits);`
  - `extern "C" int p04_encode_float64(uint64_t ieee, unsigned char *out, size_t cap, size_t *nout, int *bits);`
  - `extern "C" int p04_decode_compressed(float min, float max, float res, const unsigned char *in, size_t n, uint64_t *integer, int *bits);`
  - `extern "C" int p04_encode_compressed(float min, float max, float res, uint64_t integer, unsigned char *out, size_t cap, size_t *nout, int *bits);`
- Return codes. Every function returns `0` on success, or one of these codes, each naming exactly one refusal token from the standard at this base (the driver prints `refuse <token>`; any other return value fails the observation):

  | code | token | where the token is defined at this base |
  |---|---|---|
  | `1` | `past_end` | a read past the packet end: `third_party/serialize.py/conformance/bits.txt` (`expect refused past_end`), `docs/PACKET-WIRE-ALGORITHM.md` §1.1 GET_BITS exhaustion |
  | `2` | `nonzero_padding` | a set bit among the final byte's unused bits, or nonzero align padding: `third_party/serialize.py/conformance/end.txt` header and `align.txt`, `docs/PACKET-WIRE-ALGORITHM.md` §1.2 and §3 END |
  | `3` | `trailing_data` | a whole byte or more left after the object: `third_party/serialize.py/conformance/end.txt` header, `docs/PACKET-WIRE-ALGORITHM.md` §3 END |
  | `4` | `value_out_of_range` | a decoded value, step or length above its declared range (read side): `third_party/serialize.py/conformance/compressed_float.txt` and `string.txt` |
  | `5` | `invalid_value` | a caller value the declaration does not admit (write side), and an unusable declaration or buffer: `docs/SPEC.md` §5.1, the writer table row 10 (recommended name `invalid_value` on write) |
  | `6` | `non_finite_float` | a NaN or an infinity: `docs/SPEC.md` §4.3, `docs/PACKET-WIRE-ALGORITHM.md` §2.4 and §3.3 `float32` rows |
  | `7` | `embedded_nul` | a `0x00` among a `string`'s used bytes: `third_party/serialize.py/conformance/string.txt` |
  | `8` | `invalid_utf8` | ill-formed UTF-8 in a `string`: `third_party/serialize.py/conformance/string.txt` |

  This slot uses only the codes named below; read side uses `value_out_of_range`, write side `invalid_value`.
- A decode treats `in[0..n)` as one whole packet holding the one field (no slack bytes past `n` are guaranteed; never read `in[n]` or beyond) and ends with END. `ieee` is the raw IEEE-754 pattern as an integer (the bytes are its little-endian form). `*bits` is the field's logical bit count: 32, 64, or `wire_bits`.
- `p04_decode_float32`/`p04_decode_float64`, in this order: `n` below 4 / 8 returns `1` (`past_end`); `n` above 4 / 8 returns `3` (`trailing_data`); a non-finite pattern returns `6` (`non_finite_float`). `p04_encode_float32`/`p04_encode_float64` return `6` for a non-finite pattern and `5` (`invalid_value`) when `cap` is below 4 / 8; otherwise they write the 4 / 8 little-endian bytes and set `*nout` and `*bits`.
- `min`, `max` and `res` arrive already converted to float32 (the driver uses `strtof` on the request's decimal text). Both compressed functions compute `steps` and `wire_bits` as in THE STANDARD (with the clamp) and return `5` (`invalid_value`) when `min`, `max`, `res`, `delta` or `delta / res` is not finite, when `res <= 0`, or when `max <= min`.
- `p04_decode_compressed`, in this order: fewer than `wire_bits` bits in `n` bytes returns `1` (`past_end`); the integer above `steps` returns `4` (`value_out_of_range`); a decoded float32 value that is not finite returns `6` (`non_finite_float`); then END: a whole byte after the field returns `3` (`trailing_data`), a set unused bit returns `2` (`nonzero_padding`). On success it sets `*integer` to the step index and `*bits` to `wire_bits`.
- `p04_encode_compressed` returns `5` (`invalid_value`) for an `integer > steps` and for `cap < CEIL8(wire_bits)`; otherwise it writes the integer in `wire_bits` bits with zero padding, and sets `*nout` to `CEIL8(wire_bits)` and `*bits` to `wire_bits`. A decimal step above 2^64-1 cannot reach the call; the driver itself prints `refuse invalid_value` for it.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`p04_decode_compressed` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
