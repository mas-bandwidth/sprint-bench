---
language: csharp2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-83178dc6-b414-4917-8344-211b6517388f
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: f5ad9fe742d2ea2717752d4be28dc70152dca742115cb7e8ce80c5fea0ac415b
---
tier: pro
BASE: 96c68a4acdcec005f7b28826bc32ddd54cafb4eb
PATHS: internal/codegen/csharp2/slot_p08-packet-structs-unions.go, internal/codegen/csharp2/runtime/slot_p08-packet-structs-unions.cs, internal/codegen/csharp2/slot_p08-packet-structs-unions_test.go, compiler/carries_csharp2_p08-packet-structs-unions.go
NEEDS: none
TEST: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/csharp2/
DONE-WHEN: env DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/csharp2/
TAGS: lang=csharp2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=96c68a4acdcec005f7b28826bc32ddd54cafb4eb

# csharp2-p08-packet-structs-unions

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `csharp2` target is a Go generator under `internal/codegen/csharp2` (behind the build tag `schema_leg_csharp2`) with pre-wired slot stubs. This card fills the `p08-packet-structs-unions` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the field table) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.4 (`WRITE_SCALAR`), §3.3 (`READ_SCALAR`) and §3 (`END`). The two layouts are the packet types `ArmsDisagree` and `HoldsUneven` of `examples/Joins.schema`.

Bits pack LSB-first, fields in wire order, each field at its declared width with no padding:

| layout | fields in wire order |
|---|---|
| `ArmsDisagree` | LEAD (5 bits), FLAG (1 bit), then A (11 bits) when FLAG = 1 or B (3 bits) when FLAG = 0, then TAIL (7 bits). Both A and B are passed on encode; the untaken side consumes zero bits and reads back as zero. |
| `HoldsUneven` | LEAD (5 bits), TAG (2 bits), then the selected arm, then TAIL (11 bits). TAG = 0 selects None (zero payload bits, ARM = 0 on the wire surface), TAG = 1 selects a 3-bit arm, TAG = 2 selects a 37-bit arm. TAG = 3 refuses on decode. |

A whole packet ends per §3 (`END`, finished once, after the tail): a whole byte left after the packet body refuses as `trailing_data`, and that check takes precedence over a set bit in the unused portion of the final byte, which refuses as `nonzero_padding`. A field running past the end of the packet refuses as `past_end`. A bad union tag ends decoding at the tag.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/csharp2/csharp2.go` (a shared file, outside PATHS) never calls a slot hook, so this card cannot make `schema generate --lang csharp2` emit this slot's construct. Do not try, and do not edit `csharp2.go`. The runtime file is what this card delivers.

## THE TASK

- `internal/codegen/csharp2/runtime/slot_p08-packet-structs-unions.cs`: `namespace Schema`, `public static class P08PacketStructsUnions` with the trial method below. The referee compiles it with only its own `driver.cs` (a .NET 10 project with implicit usings disabled), without `Schema.cs`, so the file must use the `System` namespaces only (write its own `using` lines) and must not reference `BitWriter`, `BitReader`, `Refused` or any other foundation type. In the test build it is compiled together with `Schema.cs` and every other `runtime/slot_*.cs` stub in `namespace Schema`, so declare no other namespace-level type: put any helper type or method inside `P08PacketStructsUnions` (nested and private is fine).
- `internal/codegen/csharp2/slot_p08-packet-structs-unions.go` registers `registerSlot("p08-packet-structs-unions", func(u *ir.Unit) error {...})`. `Generate` never calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_csharp2_p08-packet-structs-unions.go`: leave it without a registration. Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/csharp2/slot_p08-packet-structs-unions_test.go`: replace both failing stubs. Call `Generate` on a unit with no declarations (for example `&ir.Unit{Package: "trial"}`) to get `Schema.cs` and every runtime slot file, add a `Program.cs` that exercises `Schema.P08PacketStructsUnions`, run it with `csharp2run(t, files)` from `foundation_test.go` (it builds and runs the program and fails the test if the program exits nonzero; it returns the program's combined output), and assert its output in Go. Read any fixtures in Go and pass them in as arguments or embedded literals.

The two tests are `TestSlot_Csharp2_P08PacketStructsUnions` and `TestSlot_Csharp2_P08PacketStructsUnionsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

| encode tokens | reply |
|---|---|
| `encode ArmsDisagree 21 0 1234 5 99` | `ok 16 55c7` |
| `encode ArmsDisagree 21 1 1234 5 99` | `ok 24 b534c7` |
| `encode HoldsUneven 21 0 0 1500` | `ok 18 15ee02` |
| `encode HoldsUneven 21 1 5 1500` | `ok 21 b57217` |
| `encode HoldsUneven 21 2 123456789012 1500` | `ok 55 550a8d4c5fce5d` |

Each `decode` of those packets returns the same fields (`ok BITS LEAD FLAG A B TAIL` / `ok BITS LEAD TAG ARM TAIL`), with the untaken `ArmsDisagree` side read back as zero.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Csharp2_P08PacketStructsUnions` must also prove these refusals through the same codec:

- a bad union tag: `decode HoldsUneven` of a packet whose TAG is 3 refuses as `value_out_of_range`, and decoding stops at the tag;
- a short field: dropping the last byte of the 55-bit wide packet refuses as `past_end`;
- a trailing whole byte refuses as `trailing_data`, and that verdict takes precedence over nonzero final-byte padding;
- nonzero terminal padding refuses as `nonzero_padding`;
- an out-of-domain writer argument refuses as `invalid_value`: a LEAD of 32, an A of 2048 on the taken side, a TAG of 3 on encode, an arm past its width, or a TAIL past its width.

`TestSlot_Csharp2_P08PacketStructsUnionsNegativeControl`: take the valid wide packet `550a8d4c5fce5d` in memory, drop its last byte, and require the read to refuse as `past_end`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `past_end` (a short field), `value_out_of_range` (a union tag of 3 on decode), `trailing_data` (a whole byte after the packet body; it takes precedence over padding), `nonzero_padding` (a set bit in the final byte's unused portion) and `invalid_value` (a write-side value outside its field's domain).

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee compiles the slot file with its own `driver.cs` under .NET SDK 10 and runs it, one request per process. The tokens arrive as argv and as a matching line on stdin. The slot class exposes one method:

- `public static string Run(string[] tokens)` on `Schema.P08PacketStructsUnions` returns the reply text without its newline. Requests and success replies:
  - `encode ArmsDisagree LEAD FLAG A B TAIL` returns `ok BITS HEX`; `decode ArmsDisagree HEX` returns `ok BITS LEAD FLAG A B TAIL`;
  - `encode HoldsUneven LEAD TAG ARM TAIL` returns `ok BITS HEX`; `decode HoldsUneven HEX` returns `ok BITS LEAD TAG ARM TAIL`.
- Numbers are unsigned decimal with no leading zeros; HEX is lowercase with two digits per byte, and an empty packet is `-`. BITS counts the logical packet bits before final-byte padding. A refusal returns `refuse <token>` with the tokens above.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the packet struct/union codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
