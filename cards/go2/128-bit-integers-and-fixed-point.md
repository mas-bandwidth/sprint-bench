---
language: go2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-e65a9e91-9381-48cc-9d5c-e5d89aabc35a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 86c95d4f972e57c3c7522f56140c59cef243132ec8e68266784c439a2b68f1a5
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_p05-int128-fixed.go, internal/codegen/go2/runtime/slot_p05-int128-fixed.go.tmpl, internal/codegen/go2/slot_p05-int128-fixed_test.go, compiler/carries_go2_p05-int128-fixed.go, internal/codegen/go2/runtime/slot_p05-int128-fixed.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# p05-int128-fixed

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_p05-int128-fixed.go` calls `registerSlot("p05-int128-fixed", unimplemented("p05-int128-fixed"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `internal/codegen/go2/go2.go` (outside PATHS) does not emit 128-bit or fixed-point packet fields, and this card does not change that. Make the hook return nil (`registerSlot("p05-int128-fixed", func(*ir.Unit) error { return nil })`, which needs `import "github.com/mas-bandwidth/schema/v3/ir"`; the stub has no imports).
- `internal/codegen/go2/runtime/slot_p05-int128-fixed.go.tmpl` holds two comment lines and `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into one module, so a name here is compiled with the shared runtime and with every other slot template. Do not define `run`. Prefix every package-level name with `p05`.
- `internal/codegen/go2/slot_p05-int128-fixed_test.go` holds `TestSlot_Go2_P05Int128Fixed` and `TestSlot_Go2_P05Int128FixedNegativeControl`, both `t.Parallel()` then `t.Fatalf` at base.
- `compiler/carries_go2_p05-int128-fixed.go` holds only `//go:build schema_leg_go2`, `package compiler` and a comment. Leave it without a registration. A carry would claim a generated construct this card does not emit.
- `internal/codegen/go2/runtime/slot_p05-int128-fixed.go` does not exist at base. Create it (trial contract below). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile `runtime/`.

The shared runtime `internal/codegen/go2/runtime.go.tmpl` (outside PATHS, rendered as `runtime.go`) already provides `NewBitWriter` / `PutBits` (panics when n is outside [1,32]) / `PutValue` (n in [1,64], low 32 bits first; it masks, it does not check that the value fits) / `Finish`, `NewBitReader` / `GetBits` / `GetValue` / `Finish` (read-side END), `Fnv1a64`, and `*Refused` / `*InvalidValue`. It also declares unexported `bytesEqual`, `appendU16`, `appendU32`, `appendU64`, `u16le`, `u32le`, `u64le`, `kindWidth`, `skipField` and `idsDistinct`. Do not redefine any of those.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint128`, `int128`, `fixed(I,F)` and `ufixed(I,F)` rows), §4.6 (the equal-bound rule) and `docs/PACKET-WIRE-ALGORITHM.md` §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.1 (`bits_required`), §2.4 (`WRITE_SCALAR`) and §3 (`END`).

- A bare `uint128` is exactly 128 raw bits, little-endian: the value itself, no offset.
- A ranged `int128 | min = MIN, max = MAX` rides as the unsigned offset `value - MIN` in `bits_required(0, MAX - MIN)` bits: `bits_required` is the smallest bit count holding the span, and 0 bits when `MIN == MAX`. A read whose offset is above the span refuses; it never clamps.
- A `fixed(I,F)` or `ufixed(I,F)` field takes a raw scaled integer (the whole-unit value times `2^F`). With whole-unit bounds `MIN`/`MAX` the raw bounds are `MIN * 2^F` and `MAX * 2^F`, and the wire is the unsigned offset `raw - MIN * 2^F` in `bits_required(0, (MAX - MIN) * 2^F)` bits — the same ranged-offset encoding, at the scaled bounds. The declared storage width `I + F` bounds the declaration, not the wire width.
- Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero.

## THE TASK

1. Template: in `internal/codegen/go2/runtime/slot_p05-int128-fixed.go.tmpl`, add `p05`-prefixed helpers over `*BitWriter` / `*BitReader` that write and read a bare `uint128` and a ranged offset value (the natural Go carrier is `*big.Int`; the stream itself is bits, split into at most 64-bit `PutValue`/`GetValue` groups, low group first). Writes that fail the domain return `*InvalidValue` before writing. Reads that fail the packet return `*Refused` and decode nothing further. `PutValue` masks and `PutBits` panics outside [1,32], so the helpers check widths and domains themselves and never call either with a width of 0 or above 64.
2. Standalone: create `internal/codegen/go2/runtime/slot_p05-int128-fixed.go` with `func run` below. It cannot import the template or the shared runtime, so it carries its own bit cursor. Repeat the same rules. Every package-level name other than `run` starts with `p05`.
3. Tests: replace both stubs in `internal/codegen/go2/slot_p05-int128-fixed_test.go`. Use `go2run(t, pkg, generated, testSrc)` from `foundation_test.go` (`module go2test`, `go 1.26`, rendered `runtime.go`, every rendered slot template, 60-second `go test -count=1 ./...`). Pass `nil` for `generated` and drive the template helpers from `testSrc` (`package <pkg>`). Also copy the standalone file plus a `package main` `_test.go` into a module in `t.TempDir()` (`go.mod`: `module trial`, `go 1.26`) and run `go test -count=1 ./...` there (`exec.CommandContext`, timeout, inherited environment, `cmd.Dir` set). Keep `t.Parallel()`. No network. Both tests fail at base and pass only through this slot's codec. Read every corpus file from the repository at test time; never hard-code fixture bytes in the runtime or the test.

## PUBLIC VECTORS

- `third_party/serialize.py/conformance/int128.txt`, `uint128.txt` and `fixed.txt` (`docs/PACKET-WIRE-ALGORITHM.md` §6 row 4). Records are separated by blank lines; `#` lines are comments; each record has `operation` (`int128`, `uint128` or `fixed`), `name`, `param` lines (for `fixed`: `integer_bits`, `fraction_bits`, `min`, `max`), `bytes` (space-separated uppercase hex pairs, possibly empty), then `expect value = <integer>` (decimal, or `0x` hex with an optional leading minus) with `consumed <bits>` and possibly a `writer canonical` line, or `expect refused <reason>`. Run every record as one field at bit zero in a whole packet: an accepted record must decode to exactly that value and bit count and re-encode to the same bytes; a refused record must refuse with the record's own token (`value_out_of_range`, `past_end`).
- The `fixed` records' `min`/`max` are whole-unit bounds: `fixed(I,F)` with `min = -100, max = 100` has raw bounds `-100 * 2^F`/`100 * 2^F`.
- Worked example: `fixed` with `I = 8, F = 8, min = -100, max = 100` and raw value `-832` encodes to `ok 16 c060` and decodes back to `-832`.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Go2_P05Int128Fixed` also proves these, all through the same codec:

- a read offset one above the span refuses as `value_out_of_range` (the `fixed.txt` record `fixed-q8-8-refuse-offset-one-past-the-raw-span` is one);
- a write outside its domain refuses as `invalid_value`: an `int128` value below `MIN` or above `MAX`, a `uint128` value of `2^128` or `-1`, a scaled fixed raw outside its raw bounds;
- a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`.

`TestSlot_Go2_P05Int128FixedNegativeControl`: take an accepted `fixed` record's packet in memory, add one to its offset (the first byte, for the Q8.8 worked example giving offset one past a value the reader accepts — use a record whose offset is below the span), and require the read to refuse or land on a different value than the unmodified packet, while the unmodified packet read the same way gives the record's value. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `value_out_of_range` (a read offset above its span), `invalid_value` (a write-side value outside its domain), `past_end`, `trailing_data` and `nonzero_padding` (in stream order: the field read first, so `past_end` and then `value_out_of_range` win over the end checks; then §3 `END`, which refuses a whole byte left after the field as `trailing_data` before it checks the final byte's unused bits for `nonzero_padding`). Return exactly `refuse <token>`.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).

- The referee copies only `internal/codegen/go2/runtime/slot_p05-int128-fixed.go` next to its own `driver.go` (`package main`; it declares `main` and helpers whose names start with `trial`), writes `go.mod` (`module trial`, `go 1.26`), and builds with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go slot_p05-int128-fixed.go`. The file is `package main`, with no `func main`, no build constraint and standard-library imports only. A missing `run` fails the build. It defines `func run(tokens []string) string`.
- The tokens arrive as the program arguments and as the same space-separated line plus one newline on stdin. `run` returns the reply text without a newline. An empty byte string is the token `-`. Numbers are canonical decimal (no leading zero, no `+`). Hex is lowercase, two digits per byte.
- Layouts: `encode uint128 VALUE` / `decode uint128 HEX`; `encode int128 MIN MAX VALUE` / `decode int128 MIN MAX HEX`; `encode fixed I F MIN MAX RAW` / `decode fixed I F MIN MAX HEX`; `encode ufixed I F MIN MAX RAW` / `decode ufixed I F MIN MAX HEX`. `encode` returns `ok BITS HEX`; `decode` returns `ok BITS INTEGER`. BITS counts field bits before terminal byte padding.
- Return exactly those strings and do not panic. A panic, a missing function, a newline inside the reply, or any other shape fails the case.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly those in PATHS.
