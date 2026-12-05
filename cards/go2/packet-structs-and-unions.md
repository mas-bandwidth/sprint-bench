---
language: go2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-a28ffa56-9f58-471d-adb5-ee54f5077b71
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: f5ad9fe742d2ea2717752d4be28dc70152dca742115cb7e8ce80c5fea0ac415b
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_p08-packet-structs-unions.go, internal/codegen/go2/runtime/slot_p08-packet-structs-unions.go.tmpl, internal/codegen/go2/slot_p08-packet-structs-unions_test.go, compiler/carries_go2_p08-packet-structs-unions.go, internal/codegen/go2/runtime/slot_p08-packet-structs-unions.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# p08-packet-structs-unions

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_p08-packet-structs-unions.go` calls `registerSlot("p08-packet-structs-unions", unimplemented("p08-packet-structs-unions"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `internal/codegen/go2/go2.go` (outside PATHS) does not emit this card's struct/union construct, and this card does not change that. Make the hook return nil (`registerSlot("p08-packet-structs-unions", func(*ir.Unit) error { return nil })`, which needs `import "github.com/mas-bandwidth/schema/v3/ir"`; the stub has no imports).
- `internal/codegen/go2/runtime/slot_p08-packet-structs-unions.go.tmpl` holds two comment lines and `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into one module, so a name here is compiled with the shared runtime and with every other slot template. Do not define `run`. Prefix every package-level name with `p08`.
- `internal/codegen/go2/slot_p08-packet-structs-unions_test.go` holds `TestSlot_Go2_P08PacketStructsUnions` and `TestSlot_Go2_P08PacketStructsUnionsNegativeControl`, both `t.Parallel()` then `t.Fatalf` at base.
- `compiler/carries_go2_p08-packet-structs-unions.go` holds only `//go:build schema_leg_go2`, `package compiler` and a comment. Leave it without a registration. A carry would claim a generated construct this card does not emit.
- `internal/codegen/go2/runtime/slot_p08-packet-structs-unions.go` does not exist at base. Create it (trial contract below). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile `runtime/`.

The shared runtime `internal/codegen/go2/runtime.go.tmpl` (outside PATHS, rendered as `runtime.go`) already provides `NewBitWriter` / `PutBits` (panics when n is outside [1,32]) / `PutValue` (n in [1,64], low 32 bits first; it masks, it does not check that the value fits) / `Finish`, `NewBitReader` / `GetBits` / `GetValue` / `Finish` (read-side END), `Fnv1a64`, and `*Refused` / `*InvalidValue`. It also declares unexported `bytesEqual`, `appendU16`, `appendU32`, `appendU64`, `u16le`, `u32le`, `u64le`, `kindWidth`, `skipField` and `idsDistinct`. Do not redefine any of those.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the field table) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.4 (`WRITE_SCALAR`), §3.3 (`READ_SCALAR`) and §3 (`END`). The two layouts are the packet types `ArmsDisagree` and `HoldsUneven` of `examples/Joins.schema`.

Bits pack LSB-first, fields in wire order, each field at its declared width with no padding:

| layout | fields in wire order |
|---|---|
| `ArmsDisagree` | LEAD (5 bits), FLAG (1 bit), then A (11 bits) when FLAG = 1 or B (3 bits) when FLAG = 0, then TAIL (7 bits). Both A and B are passed on encode; the untaken side consumes zero bits and reads back as zero. |
| `HoldsUneven` | LEAD (5 bits), TAG (2 bits), then the selected arm, then TAIL (11 bits). TAG = 0 selects None (zero payload bits, ARM = 0 on the wire surface), TAG = 1 selects a 3-bit arm, TAG = 2 selects a 37-bit arm. TAG = 3 refuses on decode. |

A whole packet ends per §3 (`END`, finished once, after the tail): a whole byte left after the packet body refuses as `trailing_data`, and that check takes precedence over a set bit in the unused portion of the final byte, which refuses as `nonzero_padding`. A field running past the end of the packet refuses as `past_end`. A bad union tag ends decoding at the tag.

## THE TASK

1. Template: in `internal/codegen/go2/runtime/slot_p08-packet-structs-unions.go.tmpl`, add `p08`-prefixed helpers over `*BitWriter` / `*BitReader` that write and read both layouts. Writes that fail a field's domain (a LEAD of 32, an A of 2048 on the taken side, a TAG of 3 on encode, an arm past its width, a TAIL past its width) return `*InvalidValue` before writing. A decode TAG of 3 returns `*Refused` at the tag, and a short field returns `*Refused` without decoding further. `PutValue` masks and `PutBits` panics outside [1,32], so the helpers check widths and domains themselves and use `PutValue`/`GetValue` (never a width of 0 or above 64).
2. Standalone: create `internal/codegen/go2/runtime/slot_p08-packet-structs-unions.go` with `func run` below. It cannot import the template or the shared runtime, so it carries its own bit cursor. Repeat the same rules. Every package-level name other than `run` starts with `p08`.
3. Tests: replace both stubs in `internal/codegen/go2/slot_p08-packet-structs-unions_test.go`. Use `go2run(t, pkg, generated, testSrc)` from `foundation_test.go` (`module go2test`, `go 1.26`, rendered `runtime.go`, every rendered slot template, 60-second `go test -count=1 ./...`). Pass `nil` for `generated` and drive the template helpers from `testSrc` (`package <pkg>`). Also copy the standalone file plus a `package main` `_test.go` into a module in `t.TempDir()` (`go.mod`: `module trial`, `go 1.26`) and run `go test -count=1 ./...` there (`exec.CommandContext`, timeout, inherited environment, `cmd.Dir` set). Keep `t.Parallel()`. No network. Both tests fail at base and pass only through this slot's codec. Assert every field value, the bit count and the bytes in both directions.

## PUBLIC VECTORS

| encode tokens | reply |
|---|---|
| `encode ArmsDisagree 21 0 1234 5 99` | `ok 16 55c7` |
| `encode ArmsDisagree 21 1 1234 5 99` | `ok 24 b534c7` |
| `encode HoldsUneven 21 0 0 1500` | `ok 18 15ee02` |
| `encode HoldsUneven 21 1 5 1500` | `ok 21 b57217` |
| `encode HoldsUneven 21 2 123456789012 1500` | `ok 55 550a8d4c5fce5d` |

Each `decode` of those packets returns the same fields (`ok BITS LEAD FLAG A B TAIL` / `ok BITS LEAD TAG ARM TAIL`), with the untaken `ArmsDisagree` side read back as zero.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Go2_P08PacketStructsUnions` also proves these, all through the same codec:

- a bad union tag: `decode HoldsUneven` of a packet whose TAG is 3 refuses as `value_out_of_range`, and decoding stops at the tag;
- a short field: dropping the last byte of the 55-bit wide packet refuses as `past_end`;
- a trailing whole byte refuses as `trailing_data`, and that verdict takes precedence over nonzero final-byte padding;
- nonzero terminal padding refuses as `nonzero_padding`;
- an out-of-domain writer argument refuses as `invalid_value`: a LEAD of 32, an A of 2048 on the taken side, a TAG of 3 on encode, an arm past its width, or a TAIL past its width.

`TestSlot_Go2_P08PacketStructsUnionsNegativeControl`: take the valid wide packet `550a8d4c5fce5d` in memory, drop its last byte, and require the read to refuse as `past_end`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `past_end` (a short field), `value_out_of_range` (a union tag of 3 on decode), `trailing_data` (a whole byte after the packet body; it takes precedence over padding), `nonzero_padding` (a set bit in the final byte's unused portion) and `invalid_value` (a write-side value outside its field's domain). Return exactly `refuse <token>`.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).

- The referee copies only `internal/codegen/go2/runtime/slot_p08-packet-structs-unions.go` next to its own `driver.go` (`package main`; it declares `main` and helpers whose names start with `trial`), writes `go.mod` (`module trial`, `go 1.26`), and builds with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go slot_p08-packet-structs-unions.go`. The file is `package main`, with no `func main`, no build constraint and standard-library imports only. A missing `run` fails the build. It defines `func run(tokens []string) string`.
- The tokens arrive as the program arguments and as the same space-separated line plus one newline on stdin. `run` returns the reply text without a newline. An empty byte string is the token `-`. Numbers are canonical decimal (no leading zero, no `+`). Hex is lowercase, two digits per byte.
- `encode ArmsDisagree LEAD FLAG A B TAIL` returns `ok BITS HEX`; `decode ArmsDisagree HEX` returns `ok BITS LEAD FLAG A B TAIL`; `encode HoldsUneven LEAD TAG ARM TAIL` returns `ok BITS HEX`; `decode HoldsUneven HEX` returns `ok BITS LEAD TAG ARM TAIL`. BITS counts the logical packet bits before final-byte padding.
- Return exactly those strings and do not panic. A panic, a missing function, a newline inside the reply, or any other shape fails the case.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly those in PATHS.
