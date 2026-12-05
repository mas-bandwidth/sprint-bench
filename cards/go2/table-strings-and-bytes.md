---
language: go2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-0ed36d14-8d73-4cd3-a0c8-312b06497c0e
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 37df9e4b238de76b478147a635ba5d55987478929e68c58e89976e616e78076a
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_t04-table-strings-bytes.go, internal/codegen/go2/runtime/slot_t04-table-strings-bytes.go.tmpl, internal/codegen/go2/slot_t04-table-strings-bytes_test.go, compiler/carries_go2_t04-table-strings-bytes.go, internal/codegen/go2/runtime/slot_t04-table-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# t04-table-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_t04-table-strings-bytes.go` calls `registerSlot("t04-table-strings-bytes", unimplemented("t04-table-strings-bytes"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `internal/codegen/go2/go2.go` (outside PATHS) does not emit this card's table construct, and this card does not change that. Make the hook return nil (`registerSlot("t04-table-strings-bytes", func(*ir.Unit) error { return nil })`, which needs `import "github.com/mas-bandwidth/schema/v3/ir"`; the stub has no imports).
- `internal/codegen/go2/runtime/slot_t04-table-strings-bytes.go.tmpl` holds two comment lines and `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into one module, so a name here is compiled with the shared runtime and with every other slot template. Do not define `run`. Prefix every package-level name with `t04`.
- `internal/codegen/go2/slot_t04-table-strings-bytes_test.go` holds `TestSlot_Go2_T04TableStringsBytes` and `TestSlot_Go2_T04TableStringsBytesNegativeControl`, both `t.Parallel()` then `t.Fatalf` at base.
- `compiler/carries_go2_t04-table-strings-bytes.go` holds only `//go:build schema_leg_go2`, `package compiler` and a comment. Leave it without a registration. A carry would claim a generated construct this card does not emit.
- `internal/codegen/go2/runtime/slot_t04-table-strings-bytes.go` does not exist at base. Create it (trial contract below). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile `runtime/`.

The shared runtime `internal/codegen/go2/runtime.go.tmpl` (outside PATHS, rendered as `runtime.go`) already provides `NewBitWriter` / `PutValue` / `Finish`, `NewBitReader` / `GetValue` / `Finish`, `Fnv1a64` (the id-table hash), `MaxIdTableEntries`, `*Refused` / `*InvalidValue` and `*LoadReport`. It also declares unexported `bytesEqual`, `appendU16`, `appendU32`, `appendU64`, `u16le`, `u32le`, `u64le`, `kindWidth`, `skipField` and `idsDistinct`. Do not redefine any of those.

## THE STANDARD

The wire for this slot is the Form-1 table wire of `docs/SPEC-TABLES.md` §3, the §16 value representation and the §22 canonical writes. The unit is `tables/t04pilot/Note.schema`:

```
table Note
{
    title   string(24)
    payload bytes(24)
    seq     int32 = 7 | min = 0, max = 1000
}
```

A Form-1 packet is the form byte `1`, then one entry per field whose value differs from its declared default (a field holding its default is elided), then the terminator `0`, then the id table, then the field count as an unsigned 64-bit little-endian integer. Each entry is a natural-number reference (the field's 1-based position in the id table), a one-byte kind, and the value at its kind's constant little-endian width. The id table holds one 8-byte FNV-1a-64 hash of each written field's name, little-endian, in entry order; the trailing count is the number of ids. Kind codes: `2` int8, `3` int16, `4` int32, `5` int64, `6` uint8, `7` uint16, `8` uint32, `9` uint64, `12` string, `14` bytes. A string value rides as a natural-number byte length then its bytes; a bytes value rides as a blob: a natural-number total length, the byte `6`, a natural-number byte length, then the payload. A string's used bytes must be well-formed UTF-8 with no interior `0x00`, and a text or bytes value longer than its declared bound refuses. A reader accepts a stored kind inside the field's own signed (`2..5`) or unsigned (`6..9`) family at or below the declared kind (a lawful widening), applies the declared default to elided fields, and refuses a value outside its declared `min..max`. A natural number is canonical unsigned LEB128: minimal, at most 64 bits.

## THE TASK

1. Template: in `internal/codegen/go2/runtime/slot_t04-table-strings-bytes.go.tmpl`, add `t04`-prefixed helpers that encode a Note record to its Form-1 packet and decode a packet back (the shared `Fnv1a64` is the id hash). A field outside its domain on write returns `*InvalidValue`; every damaged frame returns `*Refused` and decodes nothing further. Helpers check every length before reading and never panic on short or malformed input.
2. Standalone: create `internal/codegen/go2/runtime/slot_t04-table-strings-bytes.go` with `func run` below. It cannot import the template or the shared runtime, so it carries its own FNV-1a-64, ULEB128, UTF-8 and little-endian helpers (Go's `unicode/utf8` package is standard library and available). Repeat the same rules. Every package-level name other than `run` starts with `t04`.
3. Tests: replace both stubs in `internal/codegen/go2/slot_t04-table-strings-bytes_test.go`. Use `go2run(t, pkg, generated, testSrc)` from `foundation_test.go` (`module go2test`, `go 1.26`, rendered `runtime.go`, every rendered slot template, 60-second `go test -count=1 ./...`). Pass `nil` for `generated` and drive the template helpers from `testSrc` (`package <pkg>`). Also copy the standalone file plus a `package main` `_test.go` into a module in `t.TempDir()` (`go.mod`: `module trial`, `go 1.26`) and run `go test -count=1 ./...` there (`exec.CommandContext`, timeout, inherited environment, `cmd.Dir` set). Keep `t.Parallel()`. No network. Both tests fail at base and pass only through this slot's codec. Assert every field value, the bit count and the bytes in both directions.

## PUBLIC VECTORS

- The all-defaults record encodes through `encode Note title=s: payload=b: seq=7` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with text, bytes and a sequence value round-trips: decoding its packet reports all three values, and encoding those values reproduces the packet byte for byte. Text and byte tokens carry their payload as hex after `s:` and `b:` (`s:` with nothing after it is the empty string).

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Go2_T04TableStringsBytes` also proves these, all through the same codec; every damaged frame refuses as `wire_damaged`:

- a truncated packet (the defaults packet without its last byte);
- a wrong form byte, a missing or trailing id count, or a duplicate field id;
- a stored value outside its field's declared domain (a `seq` of 1001, a title of 25 bytes, a title holding an interior `0x00`, or ill-formed UTF-8 in a title);
- an unknown kind byte, or a text value carried at the wrong kind;
- an encode argument outside its domain (a title of 25 bytes, an interior `0x00`, ill-formed UTF-8, or a missing or misspelled field token — the standalone surface refuses those token shapes itself).

`TestSlot_Go2_T04TableStringsBytesNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to refuse or land on different values than the unmodified packet, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

The one refusal token is `wire_damaged`, for every damaged frame and every out-of-domain encode argument these rules cover. Return exactly `refuse wire_damaged`.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).

- The referee copies only `internal/codegen/go2/runtime/slot_t04-table-strings-bytes.go` next to its own `driver.go` (`package main`; it declares `main` and helpers whose names start with `trial`), writes `go.mod` (`module trial`, `go 1.26`), and builds with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go slot_t04-table-strings-bytes.go`. The file is `package main`, with no `func main`, no build constraint and standard-library imports only. A missing `run` fails the build. It defines `func run(tokens []string) string`.
- The tokens arrive as the program arguments and as the same space-separated line plus one newline on stdin. `run` returns the reply text without a newline. An empty byte string is the token `-`. Numbers are canonical decimal (no leading zero, no `+`). Hex is lowercase, two digits per byte.
- `encode Note title=s:UTF8HEX payload=b:BYTEHEX seq=INT` returns `ok BITS HEX`; `decode Note HEX` (lowercase hex, a hyphen for an empty packet) returns `ok title=s:UTF8HEX payload=b:BYTEHEX seq=INT`. Field tokens appear in the order shown, integers in canonical signed decimal. A successful write reports eight times the byte count as BITS.
- Return exactly those strings and do not panic. A panic, a missing function, a newline inside the reply, or any other shape fails the case.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly those in PATHS.
