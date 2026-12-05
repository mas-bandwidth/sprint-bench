---
language: csharp2
feature: table scalars
slot: t01-table-scalars
base: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-63262900-7049-42b8-8388-0f506d665487
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: d283fee31f3ad8ea3a693b2a0cd5795d340187aac4554b0a44683f06f2259a74
---
tier: pro
BASE: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
PATHS: internal/codegen/csharp2/slot_t01-table-scalars.go, internal/codegen/csharp2/runtime/slot_t01-table-scalars.cs, internal/codegen/csharp2/slot_t01-table-scalars_test.go, compiler/carries_csharp2_t01-table-scalars.go
NEEDS: none
TEST: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_T01TableScalars(|NegativeControl)$" ./internal/codegen/csharp2/
DONE-WHEN: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_T01TableScalars(|NegativeControl)$" ./internal/codegen/csharp2/
TAGS: lang=csharp2 slot=t01-table-scalars surface=table wave=secondary base_sha=96c68a4acdcec005f7b28826bc32ddd54cafb4eb

# csharp2-t01-table-scalars

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `csharp2` target is a Go generator under `internal/codegen/csharp2` (behind the build tag `schema_leg_csharp2`) with pre-wired slot stubs. This card fills the `t01-table-scalars` slot and edits only the files in PATHS; touch no shared file.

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

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/csharp2/csharp2.go` (a shared file, outside PATHS) never calls a slot hook, so this card cannot make `schema generate --lang csharp2` emit this slot's construct. Do not try, and do not edit `csharp2.go`. The runtime file is what this card delivers.

## THE TASK

- `internal/codegen/csharp2/runtime/slot_t01-table-scalars.cs`: `namespace Schema`, `public static class T01TableScalars` with the trial method below. The referee compiles it with only its own `driver.cs` (a .NET 10 project with implicit usings disabled), without `Schema.cs`, so the file must use the `System` namespaces only (write its own `using` lines) and must not reference `BitWriter`, `BitReader`, `Refused` or any other foundation type. In the test build it is compiled together with `Schema.cs` and every other `runtime/slot_*.cs` stub in `namespace Schema`, so declare no other namespace-level type: put any helper type or method inside `T01TableScalars` (nested and private is fine).
- `internal/codegen/csharp2/slot_t01-table-scalars.go` registers `registerSlot("t01-table-scalars", func(u *ir.Unit) error {...})`. `Generate` never calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_csharp2_t01-table-scalars.go`: leave it without a registration. Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/csharp2/slot_t01-table-scalars_test.go`: replace both failing stubs. Call `Generate` on a unit with no declarations (for example `&ir.Unit{Package: "trial"}`) to get `Schema.cs` and every runtime slot file, add a `Program.cs` that exercises `Schema.T01TableScalars`, run it with `csharp2run(t, files)` from `foundation_test.go` (it builds and runs the program and fails the test if the program exits nonzero; it returns the program's combined output), and assert its output in Go. Read any fixtures in Go and pass them in as arguments or embedded literals.

The two tests are `TestSlot_Csharp2_T01TableScalars` and `TestSlot_Csharp2_T01TableScalarsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- The all-defaults record encodes through `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` to `ok 80 01000000000000000000`: the form byte, the terminator, and an empty id table with count zero.
- A record with every field off its default round-trips: decoding its packet reports all four values, and encoding those values reproduces the packet byte for byte.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Csharp2_T01TableScalars` must also prove refusals through the same codec; every damaged frame refuses as `wire_damaged`:

- a truncated packet (the defaults packet without its last byte);
- a wrong form byte, a missing or trailing id count, or a duplicate field id;
- a stored value outside its field's declared range (an `alpha` of 1001 on the wire);
- an unknown kind byte, or a stored kind from the wrong integer family;
- an encode argument outside its domain (an `alpha` of 1001, or a missing or misspelled field token).

`TestSlot_Csharp2_T01TableScalarsNegativeControl`: take a valid non-default packet in memory, change one byte of its id table so the field reference names no declared field, and require the read to refuse or land on different values than the unmodified packet, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

The one refusal token is `wire_damaged`, for every damaged frame and every out-of-domain encode argument these rules cover.

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee compiles the slot file with its own `driver.cs` under .NET SDK 10 and runs it, one request per process. The tokens arrive as argv and as a matching line on stdin. The slot class exposes one method:

- `public static string Run(string[] tokens)` on `Schema.T01TableScalars` returns the reply text without its newline. Requests and success replies:
  - `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` returns `ok BITS HEX`;
  - `decode Pilot HEX` (lowercase hex, a hyphen for an empty packet) returns `ok alpha=INT beta=INT gamma=INT delta=INT`.
- Field tokens appear in the order shown, integers in canonical signed decimal. A successful write reports eight times the byte count as BITS. A refusal returns `refuse wire_damaged`.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the Form-1 scalar table codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
