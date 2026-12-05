---
language: c2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
revision: 2
canary: sprint-cards-87e6a6dc-9044-4495-94fd-295aaea26f7a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p08-packet-structs-unions.go, internal/codegen/c2/runtime/slot_p08-packet-structs-unions.h, internal/codegen/c2/slot_p08-packet-structs-unions_test.go, compiler/carries_c2_p08-packet-structs-unions.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## Scope and native entry point

Implement the codec in `internal/codegen/c2/runtime/slot_p08-packet-structs-unions.h`. At BASE, `internal/codegen/c2/slot_p08-packet-structs-unions.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_c2_p08-packet-structs-unions.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p08-packet-structs-unions.h` in a C11 translation unit. Preserve its `C2_SLOT_P08_PACKET_STRUCTS_UNIONS_H` include guard. Put the definition in this header with internal linkage. Include `<stddef.h>` for `size_t`.

```c
static inline const char *c2_p08_run(int argc, const char *const argv[], size_t *reply_len);
```

Give other header-local functions a `c2_p08_` prefix. Every generated unit header includes all slot headers after `c2_runtime.h`. The trial makes the pinned foundation `c2_runtime.h` available and links `c2_runtime.c`. You may use their public APIs and the C standard library.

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

Implement `TestSlot_C2_P08PacketStructsUnions` and `TestSlot_C2_P08PacketStructsUnionsNegativeControl` in `internal/codegen/c2/slot_p08-packet-structs-unions_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `c2run(t, files, main)`, which creates a temporary directory, writes the flat file map and `main.c`, compiles under `cc -std=c11 -O1 -Wall -Werror` and returns stdout and an error. Supply `"slot_p08-packet-structs-unions.h": runtimeStub("p08-packet-structs-unions")`, `"c2_runtime.h": []byte(runtimeHeader)` and `"c2_runtime.c": []byte(runtimeSource)` in the map and include the slot header in the caller. Check compilation, process status, and the exact bytes of each reply. For roots with golden files, `readFixture(t, name)` reads relative to `testdata/wire`, while `repoRoot(t)` locates the module root. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_c2 -skip TestSlot_ ./internal/codegen/c2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
