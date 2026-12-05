---
language: c2
feature: packet arrays
slot: p07-packet-arrays
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: b26511d445c9ba6a8dd7efee53d708c291fea6427c0018a14389b3af05d3fdfd
canary: sprint-cards-4e1e4137-caa9-480a-9b3a-2d6ffbc826a9
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p07-packet-arrays.go, internal/codegen/c2/runtime/slot_p07-packet-arrays.h, internal/codegen/c2/slot_p07-packet-arrays_test.go, compiler/carries_c2_p07-packet-arrays.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## Scope and native entry point

Implement the codec in `internal/codegen/c2/runtime/slot_p07-packet-arrays.h`. At BASE, `internal/codegen/c2/slot_p07-packet-arrays.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_c2_p07-packet-arrays.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p07-packet-arrays.h` in a C11 translation unit. Preserve its `C2_SLOT_P07_PACKET_ARRAYS_H` include guard. Put the definition in this header with internal linkage. Include `<stddef.h>` for `size_t`.

```c
static inline const char *c2_p07_run(int argc, const char *const argv[], size_t *reply_len);
```

Give other header-local functions a `c2_p07_` prefix. Every generated unit header includes all slot headers after `c2_runtime.h`. The trial makes the pinned foundation `c2_runtime.h` available and links `c2_runtime.c`. You may use their public APIs and the C standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

## Fixed and counted packet arrays of uint16

This task covers one array field at bit zero. Fixed arrays contain exactly N bare uint16 elements. Counted arrays have inclusive bounds MIN and MAX. Encode the count minus MIN in the bit length of MAX minus MIN and immediately follow it with the used elements. Each element consumes 16 bits, low bit first, including when the first element starts partway through a byte. The fixed layout has no count prefix. See `docs/SPEC.md` §4.6 and `docs/PACKET-WIRE-ALGORITHM.md` §§2–3.

| Token array in order | Success |
|---|---|
| `encode fixed N N VALUES` or `encode counted MIN MAX VALUES` | `ok BITS HEX` |
| `decode fixed N N HEX` or `decode counted MIN MAX HEX` | `ok BITS VALUES` |

VALUES is one comma-separated token containing decimal elements in storage order, with `-` for no elements. On write check the count and every element (0–65535), returning `refuse invalid_value` for violations. On read a short count or element returns `refuse past_end`. Check a spare count code before visiting any elements and return `refuse value_out_of_range`. At END, check for a whole extra byte first and return `refuse trailing_data` if one remains. Then check unused high bits in the final byte and return `refuse nonzero_padding` if any is set. Each refusal reply must name its exact native reason. BITS counts the prefix and used elements. With separate destination storage, writes into a counted array affect only its used prefix.

The public examples `encode fixed 4 4 1,2,3,4` and `encode counted 2 6 1,2` return `ok 64 0100020003000400` and `ok 35 0800100000` respectively. Decode both and check order and logical bit count. Exercise different bounds, an empty [..N] array, both counted endpoints, a non-byte-aligned prefix, uint16 extremes, a fixed-count mismatch, and a truncated element. In NegativeControl create a temporary copy of a valid [2..6] packet and change only its three-bit count code to 5 (count 7). Require `refuse value_out_of_range` before the decoder reads elements. Also verify the original separately. Removing the count bound check must fail the mutation test.

## Public gate

Implement `TestSlot_C2_P07PacketArrays` and `TestSlot_C2_P07PacketArraysNegativeControl` in `internal/codegen/c2/slot_p07-packet-arrays_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `c2run(t, files, main)`, which creates a temporary directory, writes the flat file map and `main.c`, compiles under `cc -std=c11 -O1 -Wall -Werror` and returns stdout and an error. Supply `"slot_p07-packet-arrays.h": runtimeStub("p07-packet-arrays")`, `"c2_runtime.h": []byte(runtimeHeader)` and `"c2_runtime.c": []byte(runtimeSource)` in the map and include the slot header in the caller. Check compilation, process status, and the exact bytes of each reply. For roots with golden files, `readFixture(t, name)` reads relative to `testdata/wire`, while `repoRoot(t)` locates the module root. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_c2 -skip TestSlot_ ./internal/codegen/c2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
