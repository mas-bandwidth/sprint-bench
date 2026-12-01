---
language: cpp2
feature: ranged integers
slot: p03-ranged-int
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-6f91254b-5819-479f-b498-d0adba98bfa4
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p03-ranged-int.go, internal/codegen/cpp2/runtime/slot_p03-ranged-int.hpp, internal/codegen/cpp2/slot_p03-ranged-int_test.go, compiler/carries_cpp2_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P03RangedInt(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P03RangedInt(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p03-ranged-int surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

# p03-ranged-int

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69, the clean-room C++20 target `cpp2` (`docs/PORT-CPP2.md`) under `//go:build schema_leg_cpp2`, package `internal/codegen/cpp2`. The four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/cpp2/slot_p03-ranged-int.go` calls `registerSlot("p03-ranged-int", unimplementedSlot("p03-ranged-int"))`. A `slotHook` is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. Packet ranged fields are emitted by `rangedFieldCode` in `cpp2.go`, a shared file outside PATHS. It already carries unsigned ranges with `min >= 0` and refuses signed, negative-minimum and degenerate ranges, and this card does not change that. Make the hook return `nil` (for example `registerSlot("p03-ranged-int", func() error { return nil })`); nothing else in this file is required.
- `internal/codegen/cpp2/runtime/slot_p03-ranged-int.hpp` is an empty header (`#pragma once`). It is embedded, `cpp2_runtime.hpp` `#include`s it at global scope after namespace `cpp2rt` closes, and the foundation oracle compiles it. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/cpp2/slot_p03-ranged-int_test.go` holds `TestSlot_Cpp2_P03RangedInt` and `TestSlot_Cpp2_P03RangedIntNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_cpp2_p03-ranged-int.go` is an empty `package compiler` file. A plain ranged integer is not a compiler carry construct, so leave it empty (a comment is fine).

## THE STANDARD

Read `docs/PORT-CPP2.md` ("THE WIRE CONTRACT", "THE RUNTIME", "THE SLOTS", "THE HARNESS"), docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §2.1 (bits_required), §2.4 PUT_RANGED, §3.2 GET_RANGED and §6 (the byte oracle). Read expected bytes and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- bits_required = 0 iff min==max else bitlen(max-min), computed in the unsigned 64-bit domain.
- Write offset = uint64(value) - uint64(min), LSB-first, low 32-bit group first.
- Read refuses iff offset > uint64(max) - uint64(min). Reject, never clamp.
- Stay in the unsigned domain end to end (ranges crossing zero, spans above 2^31 and above 2^63). A degenerate range uses zero bits.

## THE TASK

1. Runtime: `internal/codegen/cpp2/runtime/slot_p03-ranged-int.hpp`. Use only `<cstdint>` and `<cstddef>`, never `cpp2_runtime.hpp`, because the trial driver compiles this header alone and `cpp2_runtime.hpp` already includes it. It must compile clean under `c++ -std=c++20 -O1 -Wall -Werror`. Keep helper names out of the global namespace (for example `namespace p03 { ... }`). Define `p03_decode` and `p03_encode` at global scope as `extern "C" inline`. `inline` keeps them legal when `cpp2_runtime.hpp` lands in more than one translation unit, and the trial driver's later `extern "C" int p03_decode(...);` redeclares the same function. Provide:
   - bits_required, plus a small LSB-first bit writer and reader over a byte buffer with `PUT_RANGED`/`GET_RANGED` (your own names), so the test can stream several ranged fields through one buffer;
   - `p03_decode` and `p03_encode` with the exact signatures in the trial contract below, built on those helpers.
2. Test: `internal/codegen/cpp2/slot_p03-ranged-int_test.go`. Use the package's `cpp2run(t, dir, binArgs...)` from `foundation_test.go`. It compiles `dir/main.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -I dir`, runs the binary with `binArgs` and a 60-second timeout, and fails the test on a nonzero exit. In a `t.TempDir()`, write the header (embedded as `runtimeSlotHeaders`, `runtime/slot_p03-ranged-int.hpp`) and a `main.cpp` that includes it, reads the fixture paths it gets as arguments, and exits nonzero on any failed check. The package directory is the test's working directory, so the fixtures are at `../../../testdata/wire/`. Keep `t.Parallel()`, and use no network or real time beyond `cpp2run`'s timeout.

Positive vectors:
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
- Decode the golden field by field through your `GET_RANGED` and check each value and the 110-bit count (from the `.bits` file), then re-encode through `PUT_RANGED` and compare the bytes to the file. Add single-field round trips through `p03_decode`/`p03_encode` for a shifted signed range, a zero-crossing span above 2^31, the full `int64_t` range (64 bits), and a singleton (0 bits, empty buffer).

Refusals (each must refuse, never clamp): an all-ones offset above the span (for example `[0,5]` takes 3 bits, so offset 6 or 7 refuses); nonzero padding bits in the final byte; a buffer one byte short or one byte long; a non-empty buffer for a singleton; `p03_encode` of a value below `lo` or above `hi`.

NegativeControl: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (field `f0` then carries offset 255, above its span of 200), pass the copy to the program, and require the `f0` read to refuse. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee builds its own `driver.cpp` with `c++ -std=c++20 -O1 -Wall -Werror -DP03_HEADER_INCLUDED -include slot_p03-ranged-int.hpp`, using only `internal/codegen/cpp2/runtime/slot_p03-ranged-int.hpp` from your tree. The driver declares `extern "C" int p03_decode(...)` and `extern "C" int p03_encode(...)` and sends one request per run. The header must provide:
  - `extern "C" int p03_decode(int64_t lo, int64_t hi, const unsigned char *in, size_t n, int64_t *value, int *bits);`
  - `extern "C" int p03_encode(int64_t lo, int64_t hi, int64_t value, unsigned char *out, size_t cap, size_t *nout, int *bits);`
- Both return `0` on success and nonzero on refusal. A nonzero decode is reported as `"wire"` and a nonzero encode as `"range"`.
- `p03_decode` checks `lo <= hi`, then that the byte length is exactly `(bits_req + 7) / 8` (for `lo == hi`, `bits_req = 0` and `n != 0` refuses), that `offset <= static_cast<uint64_t>(hi) - static_cast<uint64_t>(lo)`, and that the high padding bits of the final byte are zero.
- `p03_encode` checks `lo <= value && value <= hi` and `cap >= (bits_req + 7) / 8`, zero-fills unused high bits, and sets `*nout` and `*bits`.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
