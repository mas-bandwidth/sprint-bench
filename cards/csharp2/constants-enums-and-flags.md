---
language: csharp2
feature: constants enums and flags
slot: p01-const-enum-flags
base: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: add56a12a80d4cd0e7f0cb4bb9d3ddc1236ea15d353ba257a27144a8313c9cd6
canary: sprint-cards-719ae827-806f-4f8e-a6f2-8f513beab0b7
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
PATHS: internal/codegen/csharp2/slot_p01-const-enum-flags.go, internal/codegen/csharp2/runtime/slot_p01-const-enum-flags.cs, internal/codegen/csharp2/slot_p01-const-enum-flags_test.go, compiler/carries_csharp2_p01-const-enum-flags.go
NEEDS: none
TEST: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/csharp2/
DONE-WHEN: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/csharp2/
TAGS: lang=csharp2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=96c68a4acdcec005f7b28826bc32ddd54cafb4eb

# csharp2-p01-const-enum-flags

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `csharp2` target is a Go generator under `internal/codegen/csharp2` (behind the build tag `schema_leg_csharp2`) with pre-wired slot stubs. This card fills the `p01-const-enum-flags` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.2 and §3.1 (`WRITE_ITEM`/`READ_ITEM`: the constant and reserved rows), §2.4 and §3.3 (`WRITE_SCALAR`/`READ_SCALAR`: the enum and flags rows) and §3 (`END`); packet-end rules are `docs/SPEC-CONFORMANCE.md` under "Packet end and the logical bit count".

The declaration is a single 13-bit packet, fields in declaration order, LSB-first with no padding between fields:

| field | width | wire rule |
|---|---|---|
| constant | 3 bits | always the value 5 |
| reserved | 2 bits | always zero; a reader refuses a set bit |
| `state` enum | 3 bits | the ordinal: 0 is None, then the four named variants at 1..4; an ordinal past 4 is spare and refuses |
| `mask` flags | 5 bits | every pattern 0..31 is legal |

A whole packet ends per §3 (`END`): its length is exactly `ceil(13 / 8)` = 2 bytes, and the final byte's unused high bits (bits 13..15) must be zero.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/csharp2/csharp2.go` (a shared file, outside PATHS) never calls a slot hook, so this card cannot make `schema generate --lang csharp2` emit this slot's construct. Do not try, and do not edit `csharp2.go`. The runtime file is what this card delivers.

## THE TASK

- `internal/codegen/csharp2/runtime/slot_p01-const-enum-flags.cs`: `namespace Schema`, `public static class P01ConstEnumFlags` with the trial method below. The referee compiles it with only its own `driver.cs` (a .NET 10 project with implicit usings disabled), without `Schema.cs`, so the file must use the `System` namespaces only (write its own `using` lines) and must not reference `BitWriter`, `BitReader`, `Refused` or any other foundation type. In the test build it is compiled together with `Schema.cs` and every other `runtime/slot_*.cs` stub in `namespace Schema`, so declare no other namespace-level type: put any helper type or method inside `P01ConstEnumFlags` (nested and private is fine).
- `internal/codegen/csharp2/slot_p01-const-enum-flags.go` registers `registerSlot("p01-const-enum-flags", func(u *ir.Unit) error {...})`. `Generate` never calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_csharp2_p01-const-enum-flags.go`: leave it without a registration. Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/csharp2/slot_p01-const-enum-flags_test.go`: replace both failing stubs. Call `Generate` on a unit with no declarations (for example `&ir.Unit{Package: "trial"}`) to get `Schema.cs` and every runtime slot file, add a `Program.cs` that exercises `Schema.P01ConstEnumFlags`, run it with `csharp2run(t, files)` from `foundation_test.go` (it builds and runs the program and fails the test if the program exits nonzero; it returns the program's combined output), and assert its output in Go. Read any fixtures in Go and pass them in as arguments or embedded literals.

The two tests are `TestSlot_Csharp2_P01ConstEnumFlags` and `TestSlot_Csharp2_P01ConstEnumFlagsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- `encode` of state 0, mask 0 is the packet `0500` (13 bits): the constant 5 in the low 3 bits and zero everywhere else.
- `decode` of `0500` gives state 0, mask 0 and 13 bits.
- The largest packet is state 4, mask 31: `encode` gives `851f` and `decode` returns state 4, mask 31.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Csharp2_P01ConstEnumFlags` must also prove these refusals through the same codec:

- a wrong constant: `decode` of `0400` refuses;
- a set reserved bit: `decode` of `0d00` refuses;
- a spare enum ordinal: `decode` of `a500` (state 5) refuses;
- a wrong packet length: `decode` of `05` (one byte) or of `050000` (three bytes) refuses;
- nonzero terminal padding: `decode` of `0520` refuses;
- an out-of-domain writer argument: `encode` of state 5, of mask 32, or of a negative value refuses.

`TestSlot_Csharp2_P01ConstEnumFlagsNegativeControl`: take the valid packet `0500` in memory, set one reserved bit (giving `0d00`), and require the read of the modified packet to refuse, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `wire` for a malformed packet (wrong constant, set reserved bit, spare enum ordinal, wrong packet length, nonzero terminal padding) and `invalid_value` for an out-of-domain writer argument.

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee compiles the slot file with its own `driver.cs` under .NET SDK 10 and runs it, one request per process. The tokens arrive as argv and as a matching line on stdin. The slot class exposes one method:

- `public static string Run(string[] tokens)` on `Schema.P01ConstEnumFlags` returns the reply text without its newline. Requests and replies:
  - `encode Sample STATE MASK` (STATE the enum ordinal 0..4, MASK the flags value 0..31, both canonical decimal) returns `ok 13 HEX`;
  - `decode Sample HEX` (HEX lowercase hexadecimal, a hyphen for zero bytes) returns `ok 13 STATE MASK`;
  - a malformed packet returns `refuse wire`; an out-of-domain writer argument returns `refuse invalid_value`.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the constants/enum/flags codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
