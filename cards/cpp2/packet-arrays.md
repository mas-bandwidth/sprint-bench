---
language: cpp2
feature: packet arrays
slot: p07-packet-arrays
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
revision: 4
cases_sha256: c86e198491de5be4c0c3772af9316d85c98a7ad2dab58cdbde1b2a5eb9db3892
canary: sprint-cards-517e3798-1bee-441a-9937-b9c76507175a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p07-packet-arrays.go, internal/codegen/cpp2/runtime/slot_p07-packet-arrays.hpp, internal/codegen/cpp2/slot_p07-packet-arrays_test.go, compiler/carries_cpp2_p07-packet-arrays.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

## Scope and native entry point

Implement the codec in `internal/codegen/cpp2/runtime/slot_p07-packet-arrays.hpp`. At BASE, `internal/codegen/cpp2/slot_p07-packet-arrays.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_cpp2_p07-packet-arrays.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p07-packet-arrays.hpp` in a C++20 translation unit. Preserve `#pragma once`. Define this inline function in namespace `cpp2rt` in the header. Include `<cstddef>` for `std::size_t`.

```cpp
namespace cpp2rt {
inline const char *p07_run(int argc, const char *const argv[], std::size_t *reply_len);
}
```

Scope auxiliary functions to this slot, for example `cpp2rt::p07_detail`. The foundation includes the header at global scope after closing its own `cpp2rt` namespace. The trial makes the pinned `cpp2_runtime.hpp` available. You may use its public APIs and the C++ standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

## Fixed and counted packet arrays of uint16

This task covers one array field at bit zero. Fixed arrays contain exactly N bare uint16 elements. Counted arrays have inclusive bounds MIN and MAX. N, MIN and MAX are decimal tokens that differ between requests: N is at least 1, and MIN is below MAX and may be 0. Derive the count width from the bounds of each request. Encode the count minus MIN in the bit length of MAX minus MIN and immediately follow it with the used elements. Each element consumes 16 bits, low bit first, including when the first element starts partway through a byte. The fixed layout has no count prefix. See `docs/SPEC.md` §4.6 and `docs/PACKET-WIRE-ALGORITHM.md` §§2–3.

| Token array in order | Success |
|---|---|
| `encode fixed N N VALUES` or `encode counted MIN MAX VALUES` | `ok BITS HEX` |
| `decode fixed N N HEX` or `decode counted MIN MAX HEX` | `ok BITS VALUES` |

VALUES is one comma-separated token containing decimal elements in storage order, with `-` for no elements. On write check the count and every element (0–65535), returning `refuse invalid_value` for violations. On read a short count or element returns `refuse past_end`. Check a spare count code before visiting any elements and return `refuse value_out_of_range`. Validate the remaining packet at END, returning `refuse trailing_data` for any whole extra byte, checked first whatever the bits of the final bytes, or `refuse nonzero_padding` for set terminal padding. Return the exact refusal token for the first failing check. The caller forwards that token unchanged. BITS counts the prefix and used elements. With separate destination storage, writes into a counted array affect only its used prefix.

The public examples `encode fixed 4 4 1,2,3,4` and `encode counted 2 6 1,2` return `ok 64 0100020003000400` and `ok 35 0800100000` respectively. Decode both and check order and logical bit count. Exercise different bounds, an empty [..N] array, both counted endpoints, a non-byte-aligned prefix, uint16 extremes, a fixed-count mismatch, and a truncated element. In NegativeControl create a temporary copy of a valid [2..6] packet and change only its three-bit count code to 5 (count 7). Require `refuse value_out_of_range` before the decoder reads elements. Also verify the original separately. Removing the count bound check must fail the mutation test.

## Public gate

Implement `TestSlot_Cpp2_P07PacketArrays` and `TestSlot_Cpp2_P07PacketArraysNegativeControl` in `internal/codegen/cpp2/slot_p07-packet-arrays_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `cpp2run(t, dir, binArgs...)`, which compiles `main.cpp` under `c++ -std=c++20 -O1 -Wall -Werror` and requires that the binary exits successfully. In `t.TempDir()`, write `[]byte(runtimeHeader)` as `cpp2_runtime.hpp`, call `stageRuntimeSlots(t, dir)` to copy the slot headers, and write a `main.cpp` that includes the slot header. For each request the caller must check the returned pointer, exact length and bytes, and exit nonzero on a mismatch. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_cpp2 -skip TestSlot_ ./internal/codegen/cpp2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
