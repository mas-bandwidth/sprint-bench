---
language: c2
feature: ranged integers
slot: p03-ranged-int
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-22aa701f-da1c-4bb6-8da9-f62419e0bc16
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p03-ranged-int.go, internal/codegen/c2/runtime/slot_p03-ranged-int.h, internal/codegen/c2/slot_p03-ranged-int_test.go, compiler/carries_c2_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P03RangedInt(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P03RangedInt(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p03-ranged-int surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit c8552ba62114ae951e3d9f789f5c688995c6f3bc, the clean-room C11 target `c2` under `//go:build schema_leg_c2`, package `internal/codegen/c2`. The slot's four files in PATHS exist as pre-wired stubs. What each one is at this base:

- `internal/codegen/c2/slot_p03-ranged-int.go` registers `registerSlot("p03-ranged-int", func() error { return unimplementedSlot("p03-ranged-int") })`. A slot hook is a `func() error` and nothing in `Generate` calls it, so it cannot emit code. `Generate` in `c2.go` (a shared file, not in PATHS) still refuses every ranged field (`scalarOf` rejects `f.HasIntRange`), and this card does not change that. Make the hook return `nil`; nothing else in this file is required.
- `internal/codegen/c2/runtime/slot_p03-ranged-int.h` is an empty include-guarded header. It is embedded and emitted beside every unit, and every emitted unit header `#include`s it. It is the slot's executable surface: the trial driver and your test both compile it.
- `internal/codegen/c2/slot_p03-ranged-int_test.go` holds `TestSlot_C2_P03RangedInt` and `TestSlot_C2_P03RangedIntNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_c2_p03-ranged-int.go` is an empty `package compiler` file. A plain ranged integer is not a compiler carry construct, so leave it empty (a comment is fine).

## THE STANDARD

Read `docs/PORT-C2.md` ("THE WIRE CONTRACT", "THE RUNTIME", "THE SLOTS", "THE HARNESS"), docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §2.1 (bits_required), §2.4 PUT_RANGED, §3.2 GET_RANGED and §6 (the byte oracle). Read expected bytes and bit counts from the fixture files. Never paste fixture bytes into the runtime or the test.

- bits_required = 0 iff min==max else bitlen(max-min), computed in the unsigned 64-bit domain.
- Write offset = (uint64_t)value - (uint64_t)min, LSB-first, low 32-bit group first.
- Read refuses iff offset > (uint64_t)max - (uint64_t)min. Reject, never clamp.
- Stay in the unsigned domain end to end (ranges crossing zero, spans above 2^31 and above 2^63). A degenerate range uses zero bits.

## THE TASK

1. Runtime: `internal/codegen/c2/runtime/slot_p03-ranged-int.h`. Use only `<stdint.h>` and `<stddef.h>`, never `c2_runtime.h`, because the trial driver compiles this header alone. It must compile clean under `cc -std=c11 -O1 -Wall -Werror`. Define every function `static inline`. The header lands in two translation units of every emitted program (`<unit>.c` and the test's `main.c`), so a non-static definition is a duplicate symbol at link time and breaks `TestFoundationOracle`. `static inline` is also not an unused-function warning. A later plain prototype `int p03_decode(...);` (the trial driver's) refers to the same internal function (C11 §6.2.2), which is valid. Prefix every name with `p03_`. Provide:
   - `p03_bits_required(int64_t lo, int64_t hi)`, plus a small LSB-first bit writer and reader over a byte buffer with `PUT_RANGED`/`GET_RANGED` (your own names), so the test can stream several ranged fields through one buffer;
   - `p03_decode` and `p03_encode` with the exact signatures in the trial contract below, built on those helpers.
2. Test: `internal/codegen/c2/slot_p03-ranged-int_test.go`. Use the package's `c2run(t, files, main)` from `foundation_test.go`. It writes `files` and `main.c` to a `t.TempDir()`, compiles every `.c` with `cc -std=c11 -O1 -Wall -Werror -I <dir>`, runs the binary with a 60-second timeout, and returns stdout. Take the header from the package's `runtimeStub("p03-ranged-int")` (the embedded copy), put it in `files["slot_p03-ranged-int.h"]`, and write a C `main` that includes it. Use `readFixture(t, "bench_ints.bin")` and `cArray(...)` from `foundation_test.go` to hand fixture bytes to C. Assert what the program prints. Keep `t.Parallel()`, and use no network or real time beyond `c2run`'s timeout.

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
- Decode the golden field by field through your `GET_RANGED` and check each value and the 110-bit count, then re-encode through `PUT_RANGED` and compare the bytes to the file. Add single-field round trips through `p03_decode`/`p03_encode` for a shifted signed range, a zero-crossing span above 2^31, the full `int64` range (64 bits), and a singleton (0 bits, empty buffer).

Refusals (each must refuse, never clamp): an all-ones offset above the span (for example `[0,5]` takes 3 bits, so offset 6 or 7 refuses); nonzero padding bits in the final byte; a buffer one byte short or one byte long; a non-empty buffer for a singleton; `p03_encode` of a value below `lo` or above `hi`.

NegativeControl: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (field `f0` then carries offset 255, above its span of 200), read the copy back in, and require the `f0` read to refuse. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee copies only `internal/codegen/c2/runtime/slot_p03-ranged-int.h` next to its own `driver.c`, which `#include`s the header and declares `int p03_decode(...)` and `int p03_encode(...)`. It builds with `cc -std=c11 -O1 -Wall -Werror -o driver driver.c` and sends one request per run. The header must provide:
  - `int p03_decode(int64_t lo, int64_t hi, const unsigned char *in, size_t n, int64_t *value, int *bits);`
  - `int p03_encode(int64_t lo, int64_t hi, int64_t value, unsigned char *out, size_t cap, size_t *nout, int *bits);`
- Both return `0` on success and nonzero on refusal. A nonzero decode is reported as `"wire"` and a nonzero encode as `"range"`.
- `p03_decode` checks `lo <= hi`, then that the byte length is exactly `(bits_req + 7) / 8` (for `lo == hi`, `bits_req = 0` and `n != 0` refuses), that `offset <= (uint64_t)hi - (uint64_t)lo`, and that the high padding bits of the final byte are zero. It then sets `*value` and `*bits = bits_req`.
- `p03_encode` checks `lo <= value && value <= hi` and `cap >= (bits_req + 7) / 8`, zero-fills unused high padding bits, sets `*nout` and `*bits`, and returns `0`.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly the four in PATHS.
