---
language: lua2
feature: packet arrays
slot: p07-packet-arrays
base: e44817ab4e08228cb2e42533e71db74a309d5bb7
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-ebb8be1a-9d31-4fca-9fd1-57ab2e3d0d57
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e44817ab4e08228cb2e42533e71db74a309d5bb7
PATHS: internal/codegen/lua2/slot_p07-packet-arrays.go, internal/codegen/lua2/runtime/slot_p07-packet-arrays.lua, internal/codegen/lua2/slot_p07-packet-arrays_test.go, compiler/carries_lua2_p07-packet-arrays.go
NEEDS: none
TEST: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/lua2/
DONE-WHEN: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/lua2/
TAGS: lang=lua2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=e44817ab4e08228cb2e42533e71db74a309d5bb7

## Scope and native entry point

Implement the p07-packet-arrays codec in `internal/codegen/lua2/runtime/slot_p07-packet-arrays.lua`. Keep the prewired Go registration in `internal/codegen/lua2/slot_p07-packet-arrays.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Lua 5.4.8 loads this file by itself with `loadfile(path, "t", env)`, where `env` inherits standard globals and has no `M`. Assign the callable `run(tokens)` in that environment. The foundation also splices the file into its runtime chunk with the local module table `M` in scope. Put helpers inside a `do ... end` block, use one slot-local implementation and export it as `M.slot_p07_packet_arrays` in the foundation, or `run` when standalone. This keeps other slots' entry points independent. The standalone implementation has the Lua standard library available.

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

Replace both failing stubs, `TestSlot_Lua2_P07PacketArrays` and `TestSlot_Lua2_P07PacketArraysNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `lua2run(t, dir)` with a `driver.lua` in `t.TempDir()`. Exercise the standalone entry in a fresh load environment and `buildRuntime()`'s exported module function `slot_p07_packet_arrays` on the same positive and refusal inputs. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_lua2 -skip TestSlot_ ./internal/codegen/lua2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
