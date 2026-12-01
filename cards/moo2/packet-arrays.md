---
language: moo2
feature: packet arrays
slot: p07-packet-arrays
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-edbce700-97d7-43ae-9a2f-3c8238980eba
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p07-packet-arrays.go, internal/codegen/moo2/runtime/slot_p07-packet-arrays.moo, internal/codegen/moo2/slot_p07-packet-arrays_test.go, compiler/carries_moo2_p07-packet-arrays.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

## Scope and native entry point

Implement the p07-packet-arrays codec in `internal/codegen/moo2/runtime/slot_p07-packet-arrays.moo`. Keep the prewired Go registration in `internal/codegen/moo2/slot_p07-packet-arrays.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Moo 1.3.0 executes the foundation and slot in one chunk. The runtime file already defines `Moo2.slot_p07_packet_arrays()`. Implement it as `function Moo2.slot_p07_packet_arrays(tokens)` with the scoped helper functions it needs. The driver appends its caller with the foundation's local `Moo2` in scope. Keep the chunk composable with other slots by scoping helper names and returning the result from the entry function. Read `docs/lang/moo/` for the Q48.16 number model. Use exact integer-valued limbs or decimal strings whenever intermediate values exceed that model's exact range.

The input is a one-based dense array of ASCII strings in the order shown below. The function returns one complete ASCII reply string with single spaces between tokens, without a newline, printing or raising. The caller supplies the terminating newline. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal tokens use base ten, no leading zeroes and no plus sign.

## Fixed and counted packet arrays of uint16

This task covers one array field at bit zero. Fixed arrays contain exactly N bare uint16 elements. Counted arrays have inclusive bounds MIN and MAX. Encode the count minus MIN in the bit length of MAX minus MIN and immediately follow it with the used elements. Each element consumes 16 bits, low bit first, including when the first element starts partway through a byte. The fixed layout has no count prefix. See `docs/SPEC.md` §4.6 and `docs/PACKET-WIRE-ALGORITHM.md` §§2–3.

| Token array in order | Success |
|---|---|
| `encode fixed N N VALUES` or `encode counted MIN MAX VALUES` | `ok BITS HEX` |
| `decode fixed N N HEX` or `decode counted MIN MAX HEX` | `ok BITS VALUES` |

VALUES is one comma-separated token containing decimal elements in storage order, with `-` for no elements. On write check the count and every element (0–65535), returning `refuse invalid_value` for violations. On read a short count or element returns `refuse past_end`. Check a spare count code before visiting any elements and return `refuse value_out_of_range`. Validate the remaining packet at END, returning `refuse trailing_data` for any whole extra byte or `refuse nonzero_padding` for set terminal padding. BITS counts the prefix and used elements. With separate destination storage, writes into a counted array affect only its used prefix.

The public examples `encode fixed 4 4 1,2,3,4` and `encode counted 2 6 1,2` return `ok 64 0100020003000400` and `ok 35 0800100000` respectively. Decode both and check order and logical bit count. Exercise different bounds, an empty [..N] array, both counted endpoints, a non-byte-aligned prefix, uint16 extremes, a fixed-count mismatch, and a truncated element. In NegativeControl create a temporary copy of a valid [2..6] packet and change only its three-bit count code to 5 (count 7). Require `refuse value_out_of_range` before the decoder reads elements. Also verify the original separately. Removing the count bound check must fail the mutation test.

## Public gate

Replace both failing stubs, `TestSlot_Moo2_P07PacketArrays` and `TestSlot_Moo2_P07PacketArraysNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `mustPass(t, generated, driver)` with the embedded foundation and slot. The Moo driver calls `Moo2.slot_p07_packet_arrays` with token arrays, checks the complete reply, and prints PASS after its assertions. Exercise the same function in the driver layout of foundation source, slot source and caller in one chunk. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
