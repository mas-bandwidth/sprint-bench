---
language: cpp2
feature: constants enums and flags
slot: p01-const-enum-flags
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: ecc8f9f9d9dd5d203fdd788f5e6f2abcb2c6ef450857ecc7d6843f13d4af3bac
canary: sprint-cards-f6a0d9f7-9039-43fc-89b1-11c5a7925b7f
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p01-const-enum-flags.go, internal/codegen/cpp2/runtime/slot_p01-const-enum-flags.hpp, internal/codegen/cpp2/slot_p01-const-enum-flags_test.go, compiler/carries_cpp2_p01-const-enum-flags.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

## Scope and native entry point

Implement the codec in `internal/codegen/cpp2/runtime/slot_p01-const-enum-flags.hpp`. At BASE, `internal/codegen/cpp2/slot_p01-const-enum-flags.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_cpp2_p01-const-enum-flags.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p01-const-enum-flags.hpp` in a C++20 translation unit. Preserve `#pragma once`. Define this inline function in namespace `cpp2rt` in the header. Include `<cstddef>` for `std::size_t`.

```cpp
namespace cpp2rt {
inline const char *p01_run(int argc, const char *const argv[], std::size_t *reply_len);
}
```

Scope auxiliary functions to this slot, for example `cpp2rt::p01_detail`. The foundation includes the header at global scope after closing its own `cpp2rt` namespace. The trial makes the pinned `cpp2_runtime.hpp` available. You may use its public APIs and the C++ standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

## Sample packet

Use this complete public declaration for the trial layout.

```text
package flagtrial

enum State { Idle, Scan, Land, Wait }
flags Mask | max = 5 { Visible, Active }

type Sample
{
    const(5, 3)
    reserved(2)
    state State
    mask Mask
}
```

The packet has 13 logical bits. Emit constant 5 in bits 0–2, zero in bits 3–4, the enum ordinal in bits 5–7, and five raw mask bits starting at bit 8. Ordinal 0 is None and 1–4 designate the declared variants in order. All mask values from 0 to 31 are legal, including unnamed bits. Use low-bit-first fields and zero terminal padding as specified in `docs/PACKET-WIRE-ALGORITHM.md` §§1–3. The storage-less items, enum ordinals and flag widths follow `docs/SPEC.md` §§4.2–4.3. Use the Sample declaration here for the trial. The larger ProbeHeader in `examples/Wire.schema` illustrates the same storage-less rules with different widths.

| Call tokens | Successful reply |
|---|---|
| `encode Sample STATE MASK` | `ok 13 HEX` |
| `decode Sample HEX` | `ok 13 STATE MASK` |

Return `refuse wire` for the wrong length, constant, reserved bits, spare ordinal or nonzero terminal padding. Return `refuse invalid_value` for writer arguments outside their declared domains. For example, `encode Sample 0 0` returns `ok 13 0500` and `decode Sample 0500` returns `ok 13 0 0`.

Check all five ordinals and all 32 flag values against an independent bit-packing oracle, including unnamed flags. Exercise short/trailing input, spare ordinals, terminal padding and out-of-domain writes. For NegativeControl, write a valid packet to a temporary copy and flip just one constant bit, preserving the fields and length. Require the changed copy to give `refuse wire` and the original to decode. Independently set one reserved bit and require refusal. Removing the constant check must make the negative control fail.

## Public gate

Implement `TestSlot_Cpp2_P01ConstEnumFlags` and `TestSlot_Cpp2_P01ConstEnumFlagsNegativeControl` in `internal/codegen/cpp2/slot_p01-const-enum-flags_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `cpp2run(t, dir, binArgs...)`, which compiles `main.cpp` under `c++ -std=c++20 -O1 -Wall -Werror` and requires that the binary exits successfully. In `t.TempDir()`, write `[]byte(runtimeHeader)` as `cpp2_runtime.hpp`, call `stageRuntimeSlots(t, dir)` to copy the slot headers, and write a `main.cpp` that includes the slot header. For each request the caller must check the returned pointer, exact length and bytes, and exit nonzero on a mismatch. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_cpp2 -skip TestSlot_ ./internal/codegen/cpp2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
