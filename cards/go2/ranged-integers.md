---
language: go2
feature: ranged integers
slot: p03-ranged-int
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-6f056aa5-5f68-4f55-b944-8374c6fc41a3
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 351541df845a12f78d6d2c01d1467b8b0aa3cf3ce0daa7c3aa6b75aaaf0d871b
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_p03-ranged-int.go, internal/codegen/go2/runtime/slot_p03-ranged-int.go.tmpl, internal/codegen/go2/slot_p03-ranged-int_test.go, compiler/carries_go2_p03-ranged-int.go, internal/codegen/go2/runtime/slot_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P03RangedInt(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P03RangedInt(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=p03-ranged-int surface=packet wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# p03-ranged-int

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_p03-ranged-int.go` calls `registerSlot("p03-ranged-int", unimplemented("p03-ranged-int"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `go2.go` (a shared file, outside PATHS) already emits unsigned ranged packet fields and refuses ranged signed fields (`refuseField`), and this card does not change that. Make the hook return `nil` (`registerSlot("p03-ranged-int", func(*ir.Unit) error { return nil })`); nothing else in this file is required.
- `internal/codegen/go2/runtime/slot_p03-ranged-int.go.tmpl` is a runtime template holding only `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into each test module (replacing `{{.Package}}`), so code here is compiled with the emitted package.
- `internal/codegen/go2/slot_p03-ranged-int_test.go` holds `TestSlot_Go2_P03RangedInt` and `TestSlot_Go2_P03RangedIntNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_go2_p03-ranged-int.go` is an empty `package compiler` file. A plain ranged integer is not a compiler carry construct, so leave it empty (a comment is fine).
- `internal/codegen/go2/runtime/slot_p03-ranged-int.go` does not exist at base. You create it (see the trial contract). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile the `runtime/` directory.

## THE STANDARD

Work strictly from `docs/PORT-GO2.md` and the shared standard: docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §2.1 (bits_required), §2.4 (WRITE_SCALAR / PUT_RANGED), §3.2 (GET_RANGED) and §6 (the byte oracle). Read expected bytes and bit counts from `testdata/`. Never hardcode them in the runtime or the test.

- bits_required = 0 iff min==max else bitlen(max-min), computed as `bits.Len64(uint64(max) - uint64(min))`.
- Write offset = uint64(value) - uint64(min), LSB-first, low 32-bit group first.
- Read refuses iff offset > uint64(max) - uint64(min). Reject, never clamp.
- Stay in the unsigned domain end to end (ranges crossing zero, spans above 2^31 and above 2^63). A degenerate range uses zero bits.

## THE TASK

1. Runtime template: put a ranged-integer codec in `runtime/slot_p03-ranged-int.go.tmpl`, built from bits_required plus `PUT_RANGED`/`GET_RANGED` over an LSB-first bit cursor of your own (unexported names prefixed `p03`, standard library only), so a test module can stream several ranged fields through one buffer.
2. Standalone runtime: create `runtime/slot_p03-ranged-int.go` with exactly the functions in the trial contract below (it may repeat the template's code; it cannot import it).
3. Test: `internal/codegen/go2/slot_p03-ranged-int_test.go`. Use the package's `go2run(t, pkg, generated, testSrc)` from `foundation_test.go`. It writes a temporary module (`module go2test`) with the rendered runtime templates, your `generated` files and `testSrc` as `oracle_test.go`, then runs `go test -count=1 ./...` with a 60-second timeout. Pass `nil` for `generated` and drive the template codec from `testSrc` (declare `package <pkg>`). Hand fixture bytes to the module with `fixtureBytes(t, "bench_ints.bin")`, `fixtureText(t, "bench_ints.bits")` and `byteLiteral(...)`. `foundation_test.go` also provides `writeFile(t, path, content)` and `repoRoot(t)` (the repository root). Also exercise `runtime/slot_p03-ranged-int.go` itself: copy it with a `package main` `_test.go` into a module in `t.TempDir()` and run `go test` there the same way (`exec.CommandContext` with a timeout, the inherited environment). Keep `t.Parallel()`, and use no network.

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
- Decode the golden field by field through `GET_RANGED` and check each value and the 110-bit count, then re-encode through `PUT_RANGED` and compare the bytes. Add single-field round trips through `p03Encode`/`p03Decode` for a shifted signed range, a zero-crossing span above 2^31, the full `int64` range (64 bits), and a singleton (0 bits, empty slice).

Refusals (each must refuse, never clamp): an all-ones offset above the span (for example `[0,5]` takes 3 bits, so offset 6 or 7 refuses); nonzero padding bits in the final byte; a slice one byte short or one byte long; a non-empty slice for a singleton; `p03Encode` of a value below `lo` or above `hi`.

NegativeControl: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (field `f0` then carries offset 255, above its span of 200), read the copy, and require the `f0` read to refuse. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee copies only `internal/codegen/go2/runtime/slot_p03-ranged-int.go` next to its own `driver.go` (`package main`), writes `go.mod` (`module trial`, `go 1.26`), and builds with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go slot_p03-ranged-int.go`. So the file is `package main`, with no `func main`, no build constraint and standard-library imports only. A missing function fails the build. It defines:
  - `func p03Decode(lo, hi int64, in []byte) (value int64, bits int, refuse bool)`
  - `func p03Encode(lo, hi, value int64) (out []byte, bits int, refuse bool)`
- `refuse == true` is reported as `"wire"` on decode and `"range"` on encode.
- `p03Decode` checks `lo <= hi`, then that `len(in)` is exactly `(bitsReq + 7) / 8` (for `lo == hi`, `bitsReq = 0` and `len(in) != 0` refuses), that `offset <= uint64(hi) - uint64(lo)`, and that the high padding bits of the final byte are zero.
- `p03Encode` checks `lo <= hi && value >= lo && value <= hi`, packs the LSB-first unsigned offset `uint64(value) - uint64(lo)` with zero high padding bits, and returns `(out, bitsReq, false)`. A singleton returns an empty `out` and 0 bits.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly those in PATHS.
