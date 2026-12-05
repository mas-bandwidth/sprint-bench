---
language: go2
feature: packet arrays
slot: p07-packet-arrays
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
schema: https://github.com/mas-bandwidth/schema
revision: 6
cases_sha256: cee4f9e6d0fb6f2d8fa5f3c2b63696f7db0fe1af3e5dd4625f73403f9d9e2b09
canary: sprint-cards-45298d1a-6e24-4e3b-9b05-02195f9b600e
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_p07-packet-arrays.go, internal/codegen/go2/runtime/slot_p07-packet-arrays.go.tmpl, internal/codegen/go2/slot_p07-packet-arrays_test.go, compiler/carries_go2_p07-packet-arrays.go, internal/codegen/go2/runtime/slot_p07-packet-arrays.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# p07-packet-arrays

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_p07-packet-arrays.go` calls `registerSlot("p07-packet-arrays", unimplemented("p07-packet-arrays"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `internal/codegen/go2/go2.go` (outside PATHS) does not emit this card's array construct, and this card does not change that. Make the hook return nil (`registerSlot("p07-packet-arrays", func(*ir.Unit) error { return nil })`, which needs `import "github.com/mas-bandwidth/schema/v3/ir"`; the stub has no imports).
- `internal/codegen/go2/runtime/slot_p07-packet-arrays.go.tmpl` holds two comment lines and `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into one module, so a name here is compiled with the shared runtime and with every other slot template. Do not define `run`. Prefix every package-level name with `p07`.
- `internal/codegen/go2/slot_p07-packet-arrays_test.go` holds `TestSlot_Go2_P07PacketArrays` and `TestSlot_Go2_P07PacketArraysNegativeControl`, both `t.Parallel()` then `t.Fatalf` at base.
- `compiler/carries_go2_p07-packet-arrays.go` holds only `//go:build schema_leg_go2`, `package compiler` and a comment. Leave it without a registration. A carry would claim a generated construct this card does not emit.
- `internal/codegen/go2/runtime/slot_p07-packet-arrays.go` does not exist at base. Create it (trial contract below). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile `runtime/`.

The shared runtime `internal/codegen/go2/runtime.go.tmpl` (outside PATHS, rendered as `runtime.go`) already provides `NewBitWriter` / `PutBits` (panics when n is outside [1,32]) / `PutValue` (n in [1,64], low 32 bits first; it masks, it does not check that the value fits) / `Finish`, `NewBitReader` / `GetBits` / `GetValue` / `Finish` (read-side END), `Fnv1a64`, and `*Refused` / `*InvalidValue`. It also declares unexported `bytesEqual`, `appendU16`, `appendU32`, `appendU64`, `u16le`, `u32le`, `u64le`, `kindWidth`, `skipField` and `idsDistinct`. Do not redefine any of those.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uintN` and array rows) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.1 (`bits_required`), §2.3 (the fixed and counted array rule), §2.4 (the bare `uintN` row), §3 (`END`) and §3.3 (the array read).

The field is an array of bare `uint16`. Two shapes:

- A fixed array `[N]uint16` has no count prefix: exactly N elements, each 16 raw bits, in order. The logical bit count is `16 * N`.
- A counted array `[Min..Max]uint16` carries the element count first: the count code `count - Min` in `bits_required(0, Max - Min)` bits (zero bits when `Min == Max`), then the elements with no intervening alignment. The logical bit count is `bits_required(0, Max - Min) + 16 * count`.

The schema language rejects a counted array whose bounds are equal (§2.3), but the helpers and `run` of this slot take the bounds as arguments and accept `Min == Max` for a counted array: the count then costs zero bits, the array holds exactly Min elements, and the packet is the elements alone (no bytes at all when both bounds are 0).

Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero. A read whose count code is above the declared span refuses before reading any element; it never clamps.

## THE TASK

1. Template: in `internal/codegen/go2/runtime/slot_p07-packet-arrays.go.tmpl`, add `p07`-prefixed helpers over `*BitWriter` / `*BitReader` that write and read a fixed array and a counted array, with exactly these signatures:
   - `func p07WriteFixedU16(w *BitWriter, n int, values []uint64) error` and `func p07ReadFixedU16(r *BitReader, n int) ([]uint64, error)` for `[n]uint16`;
   - `func p07WriteCountedU16(w *BitWriter, min, max int, values []uint64) error` and `func p07ReadCountedU16(r *BitReader, min, max int) ([]uint64, error)` for `[min..max]uint16` (including `min == max`).
   Writes that fail the domain (wrong fixed length, a count outside [Min, Max], an element past `uint16`) return `*InvalidValue` before writing. Reads whose count code is above the span return `&Refused{Reason: "value_out_of_range"}` after consuming only the count bits. Under §3 this ranged-offset refusal is terminal. The caller observes that `BitsRead()` advanced by exactly the count width from its position on entry. A subsequent `GetBits(1)` fails even with unread payload. A short packet returns `&Refused{Reason: "past_end"}` without decoding further. Each successful helper consumes or writes exactly its array field at the caller’s current bit position. The same packet may contain fields before and after the array. Only the caller finishes the complete packet, on both write and read. `PutValue` masks and `PutBits` panics outside [1,32], so the helpers check widths and domains themselves and never call either with a width of 0 or above 64.
2. Standalone: create `internal/codegen/go2/runtime/slot_p07-packet-arrays.go` with `func run` below. It cannot import the template or the shared runtime, so it carries its own bit cursor. Repeat the same rules. Every package-level name other than `run` starts with `p07`.
3. Tests: replace both stubs in `internal/codegen/go2/slot_p07-packet-arrays_test.go`. Use `go2run(t, pkg, generated, testSrc)` from `foundation_test.go` (`module go2test`, `go 1.26`, rendered `runtime.go`, every rendered slot template, 60-second `go test -count=1 ./...`). Pass `nil` for `generated` and drive the template helpers from `testSrc` (`package <pkg>`). Also copy the standalone file plus a `package main` `_test.go` into a module in `t.TempDir()` (`go.mod`: `module trial`, `go 1.26`) and run `go test -count=1 ./...` there (`exec.CommandContext`, timeout, inherited environment, `cmd.Dir` set). Keep `t.Parallel()`. No network. Both tests fail at base and pass only through this slot's codec. Assert every element, the bit count and the bytes in both directions.

## PUBLIC VECTORS

- Fixed: `encode fixed 4 4 1,2,3,4` returns `ok 64 0100020003000400`, and decoding that image returns `ok 64 1,2,3,4`.
- Counted: `encode counted 2 6 1,2` returns `ok 35 0800100000` (the zero count code in 3 bits, then the two elements), and decoding that image returns `ok 35 1,2`.
- An empty counted list: `encode counted 2 6 -` is refused (below the minimum), while `encode counted 0 6 -` returns `ok 3 00`, and decoding that image returns `ok 3 -`.
- Equal bounds: `encode counted 3 3 1,2,3` returns `ok 48 010002000300` (no count bits), and decoding that image returns `ok 48 1,2,3`. `encode counted 0 0 -` returns `ok 0 -` (an empty packet), and `decode counted 0 0 -` returns `ok 0 -`.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Go2_P07PacketArrays` also proves these, all through the same codec:

- a spare count code: `decode counted 2 6 07` refuses as `value_out_of_range` before reading any elements;
- a fixed array with the wrong element count refuses as `invalid_value`: `encode fixed 4 4 1,2`;
- a counted array outside its bounds refuses as `invalid_value`: `encode counted 2 6 1` and seven elements for `counted 2 6`;
- an element outside `uint16` refuses as `invalid_value`: `encode fixed 1 1 65536` and `encode fixed 1 1 -1` (a negative element token is not canonical unsigned decimal, so the surface refuses it the same way);
- a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`.

`TestSlot_Go2_P07PacketArraysNegativeControl`: take the valid counted packet `0800100000` (`counted 2 6`) in memory, set the three count bits to 7 (OR the first byte with `07`, giving `0f00100000`), and require the read to refuse as `value_out_of_range`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `value_out_of_range` (a read count code beyond the declared span), `invalid_value` (a write-side count or element outside its domain), `past_end`, `nonzero_padding` and `trailing_data` (the packet-end rules of §3, in that stream order: the count check, the field read, then the end checks). So a packet too short for its count bits is `past_end`; a spare count code is `value_out_of_range` even when no element follows it; a packet too short for its elements is `past_end`; a packet with a whole byte or more left after the last element is `trailing_data`, whatever those bytes hold; and only then are nonzero unused bits in the final byte `nonzero_padding`. Return exactly `refuse <token>`. The referee requires the one token these rules assign to the request: any other refusal token is a failed case.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).

- The referee copies `internal/codegen/go2/runtime/slot_p07-packet-arrays.go` next to its own `driver.go` (`package main`; it declares `main` and helpers whose names start with `trial`), writes `go.mod` (`module trial`, `go 1.26`), and builds with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go slot_p07-packet-arrays.go`. The file is `package main`, with no `func main`, no build constraint and standard-library imports only. A missing `run` fails the build. It defines `func run(tokens []string) string`.
- The tokens arrive as the program arguments and as the same space-separated line plus one newline on stdin. `run` returns the reply text without a newline. An empty byte string is the token `-`. Numbers are canonical decimal (no leading zero, no `+`). Hex is lowercase, two digits per byte.
- Requests are five tokens: `encode|decode fixed|counted MIN MAX PAYLOAD`. For a fixed array MIN and MAX both equal its length. For `encode`, PAYLOAD is the comma-separated decimal elements, or `-` for an empty list; for `decode`, PAYLOAD is the lowercase hex packet, or `-` for empty input. On success `encode` returns `ok BITS HEX` and `decode` returns `ok BITS VALUES` (the comma-separated unsigned decimal elements, or `-` for an empty list). BITS is the logical bit position just after the last element.
- Return exactly those strings and do not panic. A panic, a missing function, a newline inside the reply, or any other shape fails the case.

## RENDERED TEMPLATE CALL SURFACE

The referee also calls the template helpers of THE TASK step 1, built apart from the standalone file (the two may repeat `p07` names). It renders `internal/codegen/go2/runtime.go.tmpl` and `internal/codegen/go2/runtime/slot_p07-packet-arrays.go.tmpl` with the package name `main`, exactly as `go2run` substitutes it, and builds them with its own `driver.go` (helpers named `trial...`) in one package, with CGO disabled and module downloads off. A missing helper or a signature other than the four above fails the build, and so every case. It sends the same five-token requests with a sixth token `template`:

- `encode`: one fresh `*BitWriter`, one call of `p07WriteFixedU16(w, N, values)` or `p07WriteCountedU16(w, MIN, MAX, values)`; on `nil` it checks `BitsWritten()` and the bytes of `Finish()`. On `*InvalidValue`, the writer must retain its original bit count and data. The referee checks this both on an empty writer and on one with a partial-byte prefix.
- `decode`: `NewBitReader` over the packet, one call of `p07ReadFixedU16(r, N)` or `p07ReadCountedU16(r, MIN, MAX)`; on `nil` it checks every element and `BitsRead()`, then `Finish()`. An error must be a `*Refused` whose `Reason` is the token the rules assign (`value_out_of_range` or `past_end`). For a spare counted-array code the referee checks the bit count and probes the terminal reader with a one-bit read. It checks the same refusal at the start of a packet and after a partial-byte field.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. Confine changes to PATHS. The compiler carry stub can stay unchanged.
