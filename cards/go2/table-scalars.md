---
language: go2
feature: table scalars
slot: t01-table-scalars
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-76d8730d-30f8-49f9-87b3-805ee261fb16
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: d283fee31f3ad8ea3a693b2a0cd5795d340187aac4554b0a44683f06f2259a74
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_t01-table-scalars.go, internal/codegen/go2/runtime/slot_t01-table-scalars.go.tmpl, internal/codegen/go2/slot_t01-table-scalars_test.go, compiler/carries_go2_t01-table-scalars.go, internal/codegen/go2/runtime/slot_t01-table-scalars.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_T01TableScalars(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_T01TableScalars(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=t01-table-scalars surface=table wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# t01-table-scalars

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_t01-table-scalars.go` calls `registerSlot("t01-table-scalars", unimplemented("t01-table-scalars"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `internal/codegen/go2/go2.go` (outside PATHS) does not emit this card's table construct, and this card does not change that. Make the hook return nil (`registerSlot("t01-table-scalars", func(*ir.Unit) error { return nil })`, which needs `import "github.com/mas-bandwidth/schema/v3/ir"`; the stub has no imports).
- `internal/codegen/go2/runtime/slot_t01-table-scalars.go.tmpl` holds two comment lines and `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into one module, so a name here is compiled with the shared runtime and with every other slot template. Do not define `run`. Prefix every package-level name with `t01`.
- `internal/codegen/go2/slot_t01-table-scalars_test.go` holds `TestSlot_Go2_T01TableScalars` and `TestSlot_Go2_T01TableScalarsNegativeControl`, both `t.Parallel()` then `t.Fatalf` at base.
- `compiler/carries_go2_t01-table-scalars.go` holds only `//go:build schema_leg_go2`, `package compiler` and a comment. Leave it without a registration. A carry would claim a generated construct this card does not emit.
- `internal/codegen/go2/runtime/slot_t01-table-scalars.go` does not exist at base. Create it (trial contract below). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile `runtime/`.

The shared runtime `internal/codegen/go2/runtime.go.tmpl` (outside PATHS, rendered as `runtime.go`) already provides `NewBitWriter` / `PutValue` / `Finish`, `NewBitReader` / `GetValue` / `Finish`, `Fnv1a64` (the id-table hash), `MaxIdTableEntries`, `*Refused` / `*InvalidValue` and `*LoadReport`. It also declares unexported `bytesEqual`, `appendU16`, `appendU32`, `appendU64`, `u16le`, `u32le`, `u64le`, `kindWidth`, `skipField` and `idsDistinct`. Do not redefine any of those.

## THE STANDARD

The wire for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. The unit is `tables/t01pilot/Pilot.schema`:

```
table Pilot
{
    alpha int16 = -7    | min = -1000, max = 1000
    beta  int32 = 12345 | min = -100000, max = 100000
    gamma int64         | min = -10000000000, max = 10000000000
    delta uint16 = 400  | min = 0, max = 60000
}
```

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64. A reader accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening), applies the declared default to elided fields, and refuses a value outside its declared `min..max`. A natural number is canonical unsigned LEB128: minimal, at most 64 bits.

## THE TASK

1. Template: in `internal/codegen/go2/runtime/slot_t01-table-scalars.go.tmpl`, add `t01`-prefixed helpers that encode a Pilot record to its Form-1 packet and decode a packet back (the shared `Fnv1a64` is the id hash). A write outside a field's declared range returns `*InvalidValue`; every damaged frame returns `*Refused` and decodes nothing further. Helpers check every length before reading and never panic on short or malformed input.
2. Standalone: create `internal/codegen/go2/runtime/slot_t01-table-scalars.go` with `func run` below. It cannot import the template or the shared runtime, so it carries its own FNV-1a-64, ULEB128 and little-endian helpers. Repeat the same rules. Every package-level name other than `run` starts with `t01`.
3. Tests: replace both stubs in `internal/codegen/go2/slot_t01-table-scalars_test.go`. Use `go2run(t, pkg, generated, testSrc)` from `foundation_test.go` (`module go2test`, `go 1.26`, rendered `runtime.go`, every rendered slot template, 60-second `go test -count=1 ./...`). Pass `nil` for `generated` and drive the template helpers from `testSrc` (`package <pkg>`). Also copy the standalone file plus a `package main` `_test.go` into a module in `t.TempDir()` (`go.mod`: `module trial`, `go 1.26`) and run `go test -count=1 ./...` there (`exec.CommandContext`, timeout, inherited environment, `cmd.Dir` set). Keep `t.Parallel()`. No network. Both tests fail at base and pass only through this slot's codec. Assert every field value, the bit count and the bytes in both directions.

## PUBLIC VECTORS

- The all-defaults record encodes through `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with every field off its default round-trips: decoding its packet reports all four values, and encoding those values reproduces the packet byte for byte.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Go2_T01TableScalars` also proves these, all through the same codec; every damaged frame refuses as `wire_damaged`:

- a truncated packet (the defaults packet without its last byte);
- a wrong form byte, a missing or trailing id count, or a duplicate field id;
- a stored value outside its field's declared range (an `alpha` of 1001 on the wire);
- an unknown kind byte, or a stored kind from the wrong integer family;
- an encode argument outside its domain (an `alpha` of 1001, or a missing or misspelled field token — the standalone surface refuses those token shapes itself).

`TestSlot_Go2_T01TableScalarsNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to refuse or land on different values than the unmodified packet, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

The one refusal token is `wire_damaged`, for every damaged frame and every out-of-domain encode argument these rules cover. Return exactly `refuse wire_damaged`.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).

- The referee copies only `internal/codegen/go2/runtime/slot_t01-table-scalars.go` next to its own `driver.go` (`package main`; it declares `main` and helpers whose names start with `trial`), writes `go.mod` (`module trial`, `go 1.26`), and builds with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go slot_t01-table-scalars.go`. The file is `package main`, with no `func main`, no build constraint and standard-library imports only. A missing `run` fails the build. It defines `func run(tokens []string) string`.
- The tokens arrive as the program arguments and as the same space-separated line plus one newline on stdin. `run` returns the reply text without a newline. An empty byte string is the token `-`. Numbers are canonical decimal (no leading zero, no `+`). Hex is lowercase, two digits per byte.
- `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` returns `ok BITS HEX`; `decode Pilot HEX` (lowercase hex, a hyphen for an empty packet) returns `ok alpha=INT beta=INT gamma=INT delta=INT`. Field tokens appear in the order shown, integers in canonical signed decimal. A successful write reports eight times the byte count as BITS.
- Return exactly those strings and do not panic. A panic, a missing function, a newline inside the reply, or any other shape fails the case.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly those in PATHS.
