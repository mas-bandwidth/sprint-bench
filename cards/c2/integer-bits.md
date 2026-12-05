---
language: c2
feature: integer bits
slot: p02-int-bits
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 4720f652fe89d8e92f398fced3082d5bd6d849303d3eea94e6483bbba4888b3d
canary: sprint-cards-37889d05-c1fb-4b1e-ad49-18dd615328a0
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p02-int-bits.go, internal/codegen/c2/runtime/slot_p02-int-bits.h, internal/codegen/c2/slot_p02-int-bits_test.go, compiler/carries_c2_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P02IntBits(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P02IntBits(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p02-int-bits surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit c8552ba62114ae951e3d9f789f5c688995c6f3bc, the clean-room C11 target `c2` under `//go:build schema_leg_c2`, package `internal/codegen/c2`. The slot's four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/c2/slot_p02-int-bits.go` registers `registerSlot("p02-int-bits", func() error { return unimplementedSlot("p02-int-bits") })`. A slot hook is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. `Generate` in `c2.go` (a shared file, not in PATHS) already emits `bool` and bare `intN`/`uintN` (widths 8/16/32/64) through `c2_runtime.h`, and refuses `bits(N)` (`scalarOf` has no case for it); this card does not change that. Make the hook return `nil`; nothing else in this file is required.
- `internal/codegen/c2/runtime/slot_p02-int-bits.h` is an empty include-guarded header (guard `C2_SLOT_P02_INT_BITS_H`). It is embedded and emitted beside every unit, and every emitted unit header `#include`s it after `c2_runtime.h` and the other slot headers. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/c2/slot_p02-int-bits_test.go` holds `TestSlot_C2_P02IntBits` and `TestSlot_C2_P02IntBitsNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_c2_p02-int-bits.go` is an empty `package compiler` file. Raw bits are not a compiler carry construct (the carry keys are table constructs), so leave it empty (a comment is fine).

## THE STANDARD

Read `docs/PORT-C2.md` ("THE WIRE CONTRACT", "THE RUNTIME", "THE SLOTS", "THE HARNESS"), docs/SPEC.md §4.3 and §4.6, and docs/PACKET-WIRE-ALGORITHM.md §1.1 (PUT_BITS/GET_BITS), §1.4 (groups wider than 32), §2.4 (WRITE_SCALAR), §3 (the reader and `END`) and §6 (the byte oracle). Read expected bytes and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- bits(N): PUT_VALUE(value,N), N in [1,64]; wider than 32 splits low-32 first.
- bare intN/uintN: exactly N raw bits; signed casts to same-width unsigned first (sign-extension corrupts).
- bool: one bit. Exhaustion mid-field refuses (bits_read+n <= 8*num_bytes checked first).
- PUT_BITS/GET_BITS width is [1,32]; degenerate widths emit no call.
- A packet read ends with `END`: a whole byte left over refuses, and nonzero unused bits in the final byte refuse. The logical bit count is the sum of the field widths (the final byte's padding is not counted).

## THE TASK

1. Runtime: `internal/codegen/c2/runtime/slot_p02-int-bits.h`. Use only `<stdint.h>` and `<stddef.h>` (and `<string.h>` if you want `memcpy`), never `c2_runtime.h`, because the trial driver compiles this header alone. It must compile clean under `cc -std=c11 -O1 -Wall -Werror`. Define every function `static inline`. The header lands in two translation units of every emitted program (`<unit>.c` and the test's `main.c`), so a non-static definition is a duplicate symbol at link time and breaks `TestFoundationOracle`. `static inline` is also not an unused-function warning. A later plain prototype `int p02_decode(...);` (the trial driver's) refers to the same internal function (C11 §6.2.2), which is valid. Prefix every name (functions, types, macros) with `p02_` / `P02_`: the header shares every emitted translation unit with `c2_runtime.h` and the other slot headers (`p03_` is taken). Provide:
   - a small LSB-first bit writer and reader over a byte buffer with `PUT_BITS`/`GET_BITS` (width [1,32]), `PUT_VALUE`/`GET_VALUE` (width [1,64], low 32 bits first) and the `END` check (your own names), so the test can stream fields of mixed widths through one buffer. The reader must not read past `in[n-1]`: the driver hands it exactly `n` bytes, with no slack (copy into a padded local buffer first if you use the 64-bit window of §1.1);
   - `p02_decode` and `p02_encode` with the exact signatures in the trial contract below, built on those helpers.
2. Test: `internal/codegen/c2/slot_p02-int-bits_test.go`. Use the package's `c2run(t, files, main)` from `foundation_test.go`. It writes `files` and `main.c` to a `t.TempDir()`, compiles every `.c` with `cc -std=c11 -O1 -Wall -Werror -I <dir>`, runs the binary with a 60-second timeout, and returns stdout and an error. Take the header from the package's `runtimeStub("p02-int-bits")` (the embedded copy), put it in `files["slot_p02-int-bits.h"]`, and write a C `main` that includes it. Use `readFixture(t, "probebits.bin")` (it reads `testdata/wire/<name>`) and `cArray(name, data)` from `foundation_test.go` (it returns a `static const uint8_t name[len] = {...};` definition) to hand fixture bytes to C; read the `.bits` files the same way and parse the decimal. Assert what the program prints. Keep `t.Parallel()` and the build tag line `//go:build schema_leg_c2` at the top, and use no network or real time beyond `c2run`'s timeout.

Positive vectors (read each golden field by field, check every value and the bit count, pass `END`, then write the values back and compare the bytes):

- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the `ProbeBits` type in `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, `sensor uint32 | min = 0, max = 4294967295`, `nonce uint64 | min = 0, max = 18446744073709551615`. The two full-range fields are 32 and 64 raw bits on the wire (their ranged offset equals the value), so the packet is five fields of widths 9, 33, 64, 32, 64. Decoding must give small=511, boundary=8589934591, wide=18364758544493064720 (0xFEDCBA9876543210), sensor=4294967295, nonce=18446744073709551615.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order, a group wider than 32 bits low 32 bits first. Decoding it must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values must reproduce the 20 bytes.
- Also round-trip a `bool` (width 1) and a signed bare `int16` value of -2 written as its same-width unsigned pattern (width 16, 0xFFFE; a sign-extended 64-bit value must not reach the stream) through `p02_encode`/`p02_decode`.
- This card does not generate code from a schema: the vectors exercise the slot's runtime codec directly.

Refusals (each must refuse with its code from the table in the trial contract, never clamp): probebits with its final byte dropped (`past_end`, code 1); probebits with one extra trailing byte (`trailing_data`, code 3); probebits with a nonzero padding bit in the final byte (bit 2 of the last byte; 202 bits leave 6 padding bits; `nonzero_padding`, code 2); `p02_encode` of 512 into `bits(9)` and of 4294967296 into width 32 (`invalid_value`, code 5).

NegativeControl: copy `probebits.bin` into `t.TempDir()`, write the copy back truncated by one byte (`os.WriteFile`), read it back in, and require `p02_decode` with widths 9, 33, 64, 32, 64 to refuse with `past_end` (code 1). The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee copies only `internal/codegen/c2/runtime/slot_p02-int-bits.h` next to its own `driver.c`, which `#include "slot_p02-int-bits.h"` and then declares the two prototypes below. It builds with `cc -std=c11 -O1 -Wall -Werror -o driver driver.c` and runs one request per process. The header must provide:
  - `int p02_decode(const int *widths, size_t count, const unsigned char *in, size_t n, uint64_t *values, int *bits);`
  - `int p02_encode(const int *widths, size_t count, const uint64_t *values, unsigned char *out, size_t cap, size_t *nout, int *bits);`
- `widths[0..count)` are the field widths in declaration order (bool is 1, `bits(N)` is N, bare `intN`/`uintN` is N). A width outside [1,64] refuses with code 5 on both calls.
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
- Codes 4, 6, 7 and 8 never apply to this slot.
- `p02_decode` reads `in[0..n)` (exactly `n` bytes, no slack): each field LSB-first in order (low 32 bits first above 32), refusing exhaustion mid-field (1), then `END` (a whole byte left over is 3, a nonzero padding bit is 2). On success it sets `values[i]` (the field's unsigned bit pattern) and `*bits` = the sum of the widths.
- `p02_encode` refuses (5) any `values[i]` that does not fit `widths[i]` bits (`values[i] >> widths[i] != 0` for widths below 64) and a `cap` below `(total + 7) / 8`, writes the fields LSB-first with zero padding in the final byte, sets `*nout = (total + 7) / 8` and `*bits = total`, and writes nothing past `out[*nout - 1]`.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
