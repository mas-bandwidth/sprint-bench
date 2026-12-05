---
language: csharp2
feature: packet arrays
slot: p07-packet-arrays
base: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-393be9d3-ed3c-401c-894e-cfe0855522ab
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: adc95faa2e8ea6bc7bf7e73a1280b460db0eca8437746987651c0139274ab808
---
tier: pro
BASE: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
PATHS: internal/codegen/csharp2/slot_p07-packet-arrays.go, internal/codegen/csharp2/runtime/slot_p07-packet-arrays.cs, internal/codegen/csharp2/slot_p07-packet-arrays_test.go, compiler/carries_csharp2_p07-packet-arrays.go
NEEDS: none
TEST: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/csharp2/
DONE-WHEN: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/csharp2/
TAGS: lang=csharp2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=96c68a4acdcec005f7b28826bc32ddd54cafb4eb

# csharp2-p07-packet-arrays

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `csharp2` target is a Go generator under `internal/codegen/csharp2` (behind the build tag `schema_leg_csharp2`) with pre-wired slot stubs. This card fills the `p07-packet-arrays` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint16` and array rows) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.1 (`bits_required`), §2.4 (the fixed and counted array rows) and §3 (`END`).

The field is an array of bare `uint16`. Two shapes:

- A fixed array `[N]uint16` has no count prefix: exactly N elements, each 16 raw bits, in order. The logical bit count is `16 * N`.
- A counted array `[Min..Max]uint16` carries the element count first: the count code `count - Min` in `bits_required(0, Max - Min)` bits (zero bits when `Min == Max`), then the elements with no intervening alignment. The logical bit count is `bits_required(0, Max - Min) + 16 * count`.

Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero. A read whose count code is above the declared span refuses before reading any element; it never clamps.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/csharp2/csharp2.go` (a shared file, outside PATHS) never calls a slot hook, so this card cannot make `schema generate --lang csharp2` emit this slot's construct. Do not try, and do not edit `csharp2.go`. The runtime file is what this card delivers.

## THE TASK

- `internal/codegen/csharp2/runtime/slot_p07-packet-arrays.cs`: `namespace Schema`, `public static class P07PacketArrays` with the trial method below. The referee compiles it with only its own `driver.cs` (a .NET 10 project with implicit usings disabled), without `Schema.cs`, so the file must use the `System` namespaces only (write its own `using` lines) and must not reference `BitWriter`, `BitReader`, `Refused` or any other foundation type. In the test build it is compiled together with `Schema.cs` and every other `runtime/slot_*.cs` stub in `namespace Schema`, so declare no other namespace-level type: put any helper type or method inside `P07PacketArrays` (nested and private is fine).
- `internal/codegen/csharp2/slot_p07-packet-arrays.go` registers `registerSlot("p07-packet-arrays", func(u *ir.Unit) error {...})`. `Generate` never calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_csharp2_p07-packet-arrays.go`: leave it without a registration. Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/csharp2/slot_p07-packet-arrays_test.go`: replace both failing stubs. Call `Generate` on a unit with no declarations (for example `&ir.Unit{Package: "trial"}`) to get `Schema.cs` and every runtime slot file, add a `Program.cs` that exercises `Schema.P07PacketArrays`, run it with `csharp2run(t, files)` from `foundation_test.go` (it builds and runs the program and fails the test if the program exits nonzero; it returns the program's combined output), and assert its output in Go. Read any fixtures in Go and pass them in as arguments or embedded literals.

The two tests are `TestSlot_Csharp2_P07PacketArrays` and `TestSlot_Csharp2_P07PacketArraysNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every element, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- Fixed: `encode fixed 4 4 1,2,3,4` returns `ok 64 0100020003000400`, and decoding that image returns `ok 64 1,2,3,4`.
- Counted: `encode counted 2 6 1,2` returns `ok 35 0800100000` (the zero count code in 3 bits, then the two elements), and decoding that image returns `ok 35 1,2`.
- An empty counted list at its minimum: `encode counted 2 6 -` is refused (below the minimum), while `encode counted 0 6 -` returns `ok 3 00`.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Csharp2_P07PacketArrays` must also prove these refusals through the same codec:

- a spare count code: `decode counted 2 6 07` refuses as `value_out_of_range` before reading any elements;
- a fixed array with the wrong element count refuses as `invalid_value`: `encode fixed 4 4 1,2`;
- a counted array outside its bounds refuses as `invalid_value`: `encode counted 2 6 1` and seven elements for `counted 2 6`;
- an element outside `uint16` refuses as `invalid_value`: `encode fixed 1 1 65536` and `encode fixed 1 1 -1`;
- a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`.

`TestSlot_Csharp2_P07PacketArraysNegativeControl`: take the valid counted packet `0800100000` in memory, set its count code to 7 (byte `07` in place of `08`'s low bits, giving packet `0f00100000`'s count field), and require the read to refuse as `value_out_of_range`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `value_out_of_range` (a read count code beyond the declared span), `invalid_value` (a write-side count or element outside its domain), `past_end`, `nonzero_padding` and `trailing_data` (the packet-end rules of §3, in that stream order: the count check, the field read, then the end checks).

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee compiles the slot file with its own `driver.cs` under .NET SDK 10 and runs it, one request per process. The tokens arrive as argv and as a matching line on stdin. The slot class exposes one method:

- `public static string Run(string[] tokens)` on `Schema.P07PacketArrays` returns the reply text without its newline. Requests are five tokens: `encode|decode fixed|counted MIN MAX PAYLOAD`. For a fixed array MIN and MAX both equal its length. For `encode`, PAYLOAD is the comma-separated decimal elements, or `-` for an empty list; for `decode`, PAYLOAD is the lowercase hex packet, or `-` for empty input.
- On success `encode` returns `ok BITS HEX` and `decode` returns `ok BITS VALUES` (the comma-separated unsigned decimal elements, or `-` for an empty list). BITS is the logical bit position just after the last element. A refusal returns `refuse <token>` with the tokens above.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the packet array codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
