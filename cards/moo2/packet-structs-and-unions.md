---
language: moo2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-58004624-ea82-47f5-91b1-683e7146a2f6
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p08-packet-structs-unions.go, internal/codegen/moo2/runtime/slot_p08-packet-structs-unions.moo, internal/codegen/moo2/slot_p08-packet-structs-unions_test.go, compiler/carries_moo2_p08-packet-structs-unions.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

## Scope and native entry point

Implement the p08-packet-structs-unions codec in `internal/codegen/moo2/runtime/slot_p08-packet-structs-unions.moo`. Keep the prewired Go registration in `internal/codegen/moo2/slot_p08-packet-structs-unions.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Moo 1.3.0 executes the foundation and slot in one chunk. The runtime file already defines `Moo2.slot_p08_packet_structs_unions()`. Implement it as `function Moo2.slot_p08_packet_structs_unions(tokens)` with the scoped helper functions it needs. The driver appends its caller with the foundation's local `Moo2` in scope. Keep the chunk composable with other slots by scoping helper names and returning the result from the entry function. Read `docs/lang/moo/` for the Q48.16 number model. Use exact integer-valued limbs or decimal strings whenever intermediate values exceed that model's exact range.

The input is a one-based dense array of ASCII strings in the order shown below. The function returns one complete ASCII reply string with single spaces between tokens, without a newline, printing or raising. The caller supplies the terminating newline. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal tokens use base ten, no leading zeroes and no plus sign.

## Conditional fields and unequal union arms

Implement the two layouts from `examples/Joins.schema`. Follow `docs/PACKET-WIRE-ALGORITHM.md` §§1–3 for low-group-first bit streams, conditional items, union tags, nested values and packet END.

| Token array in order | Success |
|---|---|
| `encode ArmsDisagree LEAD FLAG A B TAIL` | `ok BITS HEX` |
| `decode ArmsDisagree HEX` | `ok BITS LEAD FLAG A B TAIL` |
| `encode HoldsUneven LEAD TAG ARM TAIL` | `ok BITS HEX` |
| `decode HoldsUneven HEX` | `ok BITS LEAD TAG ARM TAIL` |

All value tokens use unsigned decimal. ArmsDisagree carries LEAD (5 bits), FLAG (1), A (11) when FLAG=1 or B (3) when FLAG=0, followed by TAIL (7). Both A and B arrive on encode. Ignore the untaken payload, which occupies zero bits and reads back as zero. HoldsUneven carries LEAD (5), TAG (2), the selected arm, then TAIL (11). Tag 0 selects None and uses the text token ARM=0 with no wire payload. Tag 1 carries Narrow.n (3 bits) and tag 2 carries Wide.w (37 bits). Start the tail at the current bit cursor and finish once at the end of the root packet. The write domain is the representable values for the selected layout.

Return `refuse past_end` for a short field and `refuse value_out_of_range` immediately for tag 3. At END, report `refuse trailing_data` for a whole extra byte before checking the final unused bits for `refuse nonzero_padding`. Logical BITS excludes terminal padding.

Read the following complete packet slices from the public concatenation `testdata/wire/joins.bin` at test time. Offsets are zero-based bytes. Compare both directions, the inactive storage value and the bit count.

| Offset | Length | Encode tokens | Bits |
|---|---|---|---|
| 3 | 2 | `encode ArmsDisagree 21 0 1234 5 99` | 16 |
| 13 | 3 | `encode ArmsDisagree 21 1 1234 5 99` | 24 |
| 77 | 3 | `encode HoldsUneven 21 0 0 1500` | 18 |
| 80 | 3 | `encode HoldsUneven 21 1 5 1500` | 21 |
| 83 | 7 | `encode HoldsUneven 21 2 123456789012 1500` | 55 |

For NegativeControl, write the valid wide packet to a temporary copy and set the two tag bits (bit positions 5 and 6 of its first byte) to 3. Keep the length and all other bits. Require the exact tag refusal and keep the original accepted. Separately drop the wide packet's last byte and require `refuse past_end`; flip its terminal padding bit and require `refuse nonzero_padding`.

## Public gate

Replace both failing stubs, `TestSlot_Moo2_P08PacketStructsUnions` and `TestSlot_Moo2_P08PacketStructsUnionsNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `mustPass(t, generated, driver)` with the embedded foundation and slot. The Moo driver calls `Moo2.slot_p08_packet_structs_unions` with token arrays, checks the complete reply, and prints PASS after its assertions. Exercise the same function in the driver layout of foundation source, slot source and caller in one chunk. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
