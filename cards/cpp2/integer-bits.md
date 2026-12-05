---
language: cpp2
feature: integer bits
slot: p02-int-bits
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
revision: 4
canary: sprint-cards-32e01e6b-139d-4387-8dce-b75a4f0d4894
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 5cadd3046d0029cb49dc47b18663139bc62c5406d3dcaff4cb9a835efdd700ff
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p02-int-bits.go, internal/codegen/cpp2/runtime/slot_p02-int-bits.hpp, internal/codegen/cpp2/slot_p02-int-bits_test.go, compiler/carries_cpp2_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P02IntBits(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P02IntBits(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p02-int-bits surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

# p02-int-bits

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69, the clean-room C++20 target `cpp2` (`docs/PORT-CPP2.md`) under `//go:build schema_leg_cpp2`, package `internal/codegen/cpp2`. The four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/cpp2/slot_p02-int-bits.go` calls `registerSlot("p02-int-bits", unimplementedSlot("p02-int-bits"))`. A `slotHook` is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. Packet `bool`, `bits(N)` and bare `uintN`/`intN` fields are already emitted by `emitFieldCode` in `cpp2.go`, a shared file outside PATHS, over `cpp2rt::BitWriter::putValue` and `cpp2rt::BitReader::getValue` in `cpp2_runtime.hpp` (also outside PATHS); this card does not change either file. Make the hook return `nil` (for example `registerSlot("p02-int-bits", func() error { return nil })`); nothing else in this file is required.
- `internal/codegen/cpp2/runtime/slot_p02-int-bits.hpp` is an empty header (`#pragma once` and comments). It is embedded (`runtimeSlotHeaders` in `foundation_test.go` embeds `runtime/*.hpp`), `cpp2_runtime.hpp` `#include`s it at global scope after namespace `cpp2rt` closes, beside the 35 other slot headers, and the foundation oracle compiles it. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/cpp2/slot_p02-int-bits_test.go` holds `TestSlot_Cpp2_P02IntBits` and `TestSlot_Cpp2_P02IntBitsNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_cpp2_p02-int-bits.go` is an empty `package compiler` file (build tag `schema_leg_cpp2`). The construct gate's carried constructs are table constructs; raw packet integers are not one, so leave it without a `registerCarried` call (a comment is fine).

## THE STANDARD

Read `docs/PORT-CPP2.md` ("THE RUNTIME", "THE SLOTS", "THE HARNESS"), `docs/SPEC.md` §4.3 and §4.6, and `docs/PACKET-WIRE-ALGORITHM.md` §0 (bit order), §1.1 (PUT_BITS/GET_BITS), §1.4 (PUT_VALUE/GET_VALUE), §2.4 (the `bool`, `bits(N)` and bare `intN`/`uintN` rows), §3 (READ_PACKET and END) and §6. Read expected bytes and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- `bits(N)` is `PUT_VALUE(value, N)` for N in [1,64]; a value wider than 32 bits goes low 32 bits first, then the high `N - 32` bits.
- A bare `uintN`/`intN` is exactly N raw bits; a signed value is cast to the same-width unsigned type first (sign extension corrupts the stream). `bool` is one bit.
- The primitive `PUT_BITS`/`GET_BITS` width is [1,32]. Exhaustion refuses: a read checks `bits_read + n <= 8 * num_bytes` before it loads.
- A packet read ends with END: a whole trailing byte refuses, and nonzero unused bits in the final byte refuse. A write zero-fills them.

## THE TASK

1. Runtime: `internal/codegen/cpp2/runtime/slot_p02-int-bits.hpp`. Use only standard headers such as `<cstdint>` and `<cstddef>`, never `cpp2_runtime.hpp`, because the trial driver compiles this header alone and `cpp2_runtime.hpp` already includes it. It must compile clean under `c++ -std=c++20 -O1 -Wall -Werror`, alone and inside `cpp2_runtime.hpp` beside the other slot headers. Keep helper names out of the global namespace (for example `namespace p02 { ... }`; `cpp2rt` and the other slots' names are taken). Define `p02_decode` and `p02_encode` at global scope as `extern "C" inline`: `inline` keeps them legal when `cpp2_runtime.hpp` lands in more than one translation unit, and the trial driver's own `extern "C"` declarations redeclare the same functions. Provide:
   - a small LSB-first bit writer and reader over a byte buffer with `PUT_VALUE`/`GET_VALUE` (your own names, built on a [1,32] primitive), so the test can stream several fields through one buffer;
   - `p02_decode` and `p02_encode` with the exact signatures in the trial contract below, built on those helpers.
2. Test: `internal/codegen/cpp2/slot_p02-int-bits_test.go`. Use the package's `cpp2run(t, dir, binArgs...)` from `foundation_test.go`. It compiles `dir/main.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -I dir`, runs the binary with `binArgs` and a 60-second timeout, and fails the test on a nonzero exit. In a `t.TempDir()`, write the header (read it from `runtimeSlotHeaders` at `runtime/slot_p02-int-bits.hpp`) and a `main.cpp` that includes it, reads the fixture paths it gets as arguments, and exits nonzero on any failed check. The package directory is the test's working directory, so the fixtures are at `../../../testdata/wire/`. Keep `t.Parallel()`, and use no network or real time beyond `cpp2run`'s timeout.

Positive vectors:
- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the golden of `ProbeBits` in `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, then `sensor uint32 | min = 0, max = 4294967295` and `nonce uint64 | min = 0, max = 18446744073709551615`. Those two full-range fields have no headroom, so on the wire they are exactly 32 and 64 raw unsigned bits: read the packet as raw fields of widths 9, 33, 64, 32 and 64. Decoding must give small=511, boundary=8589934591, wide=18364758544493064720, sensor=4294967295, nonce=18446744073709551615 and consume 202 bits; writing those values must reproduce the 26 bytes.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order. Decoding must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164 and consume 156 bits; writing those values must reproduce the 20 bytes.
- For both goldens, decode field by field through your reader and through `p02_decode`, check every value and the bit count (from the `.bits` file), then re-encode through your writer and through `p02_encode` and compare the bytes and the bit count. Assert each field value, not only the bytes. Add a signed round trip: an `int16` value `-2` written as 16 raw bits must be the bytes `fe ff`, and a 1-bit `bool` field.

Refusals (each must refuse; nothing is clamped or truncated): the probebits golden one byte short (exhaustion mid-field); the probebits golden one byte long (a whole trailing byte); the probebits golden with an unused padding bit of its final byte set (202 bits leave 6 unused bits); `p02_encode` of a value that does not fit its declared width (for example 512 in a 9-bit field, or 8589934592 in a 33-bit field); a width of 0 or 65.

NegativeControl: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, pass it to the program, and require the read to refuse (reads past the end must refuse). The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee builds its own `driver.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -DP03_HEADER_INCLUDED -include slot_p02-int-bits.hpp` (the macro is inert for this slot), using only `internal/codegen/cpp2/runtime/slot_p02-int-bits.hpp` from your tree. The driver declares the two functions below with `extern "C"` and runs one observation per process. The header must provide exactly:
  - `extern "C" int p02_decode(const int *widths, size_t nfields, const unsigned char *in, size_t n, uint64_t *values, int *bits);`
  - `extern "C" int p02_encode(const int *widths, size_t nfields, const uint64_t *values, unsigned char *out, size_t cap, size_t *nout, int *bits);`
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

  For this slot the return codes are 0 on success, 1 for a short read, 2 for nonzero padding, 3 for trailing bytes, and 5 for an invalid width, encode value or output capacity.
- `widths[i]` is field `i`'s raw width in bits, in declaration order. For calls whose widths are all valid, their mathematical sum is at most `INT_MAX` (the maximum value of the native `int` used for `*bits`). A larger sum is outside this ABI's input domain. Widths outside [1,64] still follow the explicit refusal rules below.
- `p02_decode` treats `in[0..n)` as one whole packet (no slack bytes past `n` are guaranteed; never read `in[n]` or beyond). In this order: a width outside [1,64] returns `5` (`invalid_value`); `n < CEIL8(sum of widths)` returns `1` (`past_end`); `n > CEIL8(sum of widths)` returns `3` (`trailing_data`); a set unused bit in the final byte returns `2` (`nonzero_padding`). On success it fills `values[0..nfields)` with the unsigned field values and sets `*bits` to the sum of the widths.
- `p02_encode` returns `5` (`invalid_value`) for a width outside [1,64], a value that does not fit its width (`value >= 2^width` for width < 64; `docs/SPEC.md` §5.1 row 2), or `cap < CEIL8(sum of widths)`. Otherwise it writes exactly `CEIL8(sum of widths)` bytes with the unused high bits of the final byte zero, sets `*nout` to that byte count and `*bits` to the sum of the widths. On success the bytes in `out[*nout..cap)` retain their incoming values. Zero fields encode to zero bytes and zero bits, preserving the entire supplied buffer. A decimal value above 2^64-1 cannot reach the call; the driver itself prints `refuse invalid_value` for it.

The referee may call the native functions with other field widths and buffer capacities. It observes the exact return code and, on success, both the bit count and the returned values or byte count and bytes. The canonical fixture remains the public interoperability check.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
