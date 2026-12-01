---
language: cpp2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-1725b0a3-fab4-4cb9-b376-7c5d6fb1bd4b
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p08-packet-structs-unions.go, internal/codegen/cpp2/runtime/slot_p08-packet-structs-unions.hpp, internal/codegen/cpp2/slot_p08-packet-structs-unions_test.go, compiler/carries_cpp2_p08-packet-structs-unions.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

## Scope and native entry point

Implement the codec in `internal/codegen/cpp2/runtime/slot_p08-packet-structs-unions.hpp`. At BASE, `internal/codegen/cpp2/slot_p08-packet-structs-unions.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_cpp2_p08-packet-structs-unions.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p08-packet-structs-unions.hpp` in a C++20 translation unit. Preserve `#pragma once`. Define this inline function in namespace `cpp2rt` in the header. Include `<cstddef>` for `std::size_t`.

```cpp
namespace cpp2rt {
inline const char *p08_run(int argc, const char *const argv[], std::size_t *reply_len);
}
```

Scope auxiliary functions to this slot, for example `cpp2rt::p08_detail`. The foundation includes the header at global scope after closing its own `cpp2rt` namespace. The trial makes the pinned `cpp2_runtime.hpp` available. You may use its public APIs and the C++ standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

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

Implement `TestSlot_Cpp2_P08PacketStructsUnions` and `TestSlot_Cpp2_P08PacketStructsUnionsNegativeControl` in `internal/codegen/cpp2/slot_p08-packet-structs-unions_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `cpp2run(t, dir, binArgs...)`, which compiles `main.cpp` under `c++ -std=c++20 -O1 -Wall -Werror` and requires that the binary exits successfully. In `t.TempDir()`, write `[]byte(runtimeHeader)` as `cpp2_runtime.hpp`, call `stageRuntimeSlots(t, dir)` to copy the slot headers, and write a `main.cpp` that includes the slot header. For each request the caller must check the returned pointer, exact length and bytes, and exit nonzero on a mismatch. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_cpp2 -skip TestSlot_ ./internal/codegen/cpp2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
