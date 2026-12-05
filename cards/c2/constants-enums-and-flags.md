---
language: c2
feature: constants enums and flags
slot: p01-const-enum-flags
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: ecc8f9f9d9dd5d203fdd788f5e6f2abcb2c6ef450857ecc7d6843f13d4af3bac
canary: sprint-cards-7fb5101c-e0bd-4ed8-8e59-ca6ab1c11adc
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p01-const-enum-flags.go, internal/codegen/c2/runtime/slot_p01-const-enum-flags.h, internal/codegen/c2/slot_p01-const-enum-flags_test.go, compiler/carries_c2_p01-const-enum-flags.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## Scope and native entry point

Implement the codec in `internal/codegen/c2/runtime/slot_p01-const-enum-flags.h`. At BASE, `internal/codegen/c2/slot_p01-const-enum-flags.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_c2_p01-const-enum-flags.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p01-const-enum-flags.h` in a C11 translation unit. Preserve its `C2_SLOT_P01_CONST_ENUM_FLAGS_H` include guard. Put the definition in this header with internal linkage. Include `<stddef.h>` for `size_t`.

```c
static inline const char *c2_p01_run(int argc, const char *const argv[], size_t *reply_len);
```

Give other header-local functions a `c2_p01_` prefix. Every generated unit header includes all slot headers after `c2_runtime.h`. The trial makes the pinned foundation `c2_runtime.h` available and links `c2_runtime.c`. You may use their public APIs and the C standard library.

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

Implement `TestSlot_C2_P01ConstEnumFlags` and `TestSlot_C2_P01ConstEnumFlagsNegativeControl` in `internal/codegen/c2/slot_p01-const-enum-flags_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `c2run(t, files, main)`, which creates a temporary directory, writes the flat file map and `main.c`, compiles under `cc -std=c11 -O1 -Wall -Werror` and returns stdout and an error. Supply `"slot_p01-const-enum-flags.h": runtimeStub("p01-const-enum-flags")`, `"c2_runtime.h": []byte(runtimeHeader)` and `"c2_runtime.c": []byte(runtimeSource)` in the map and include the slot header in the caller. Check compilation, process status, and the exact bytes of each reply. For roots with golden files, `readFixture(t, name)` reads relative to `testdata/wire`, while `repoRoot(t)` locates the module root. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_c2 -skip TestSlot_ ./internal/codegen/c2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
