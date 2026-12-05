---
language: moo2
feature: constants enums and flags
slot: p01-const-enum-flags
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: ecc8f9f9d9dd5d203fdd788f5e6f2abcb2c6ef450857ecc7d6843f13d4af3bac
canary: sprint-cards-2dd428b9-4fb1-49d4-aefc-093d59a6a41c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p01-const-enum-flags.go, internal/codegen/moo2/runtime/slot_p01-const-enum-flags.moo, internal/codegen/moo2/slot_p01-const-enum-flags_test.go, compiler/carries_moo2_p01-const-enum-flags.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

## Scope and native entry point

Implement the p01-const-enum-flags codec in `internal/codegen/moo2/runtime/slot_p01-const-enum-flags.moo`. Keep the prewired Go registration in `internal/codegen/moo2/slot_p01-const-enum-flags.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Moo 1.3.0 executes the foundation and slot in one chunk. The runtime file already defines `Moo2.slot_p01_const_enum_flags()`. Implement it as `function Moo2.slot_p01_const_enum_flags(tokens)` with the scoped helper functions it needs. The driver appends its caller with the foundation's local `Moo2` in scope. Keep the chunk composable with other slots by scoping helper names and returning the result from the entry function. Read `docs/lang/moo/` for the Q48.16 number model. Use exact integer-valued limbs or decimal strings whenever intermediate values exceed that model's exact range.

The input is a one-based dense array of ASCII strings in the order shown below. The function returns one complete ASCII reply string with single spaces between tokens, without a newline, printing or raising. The caller supplies the terminating newline. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal tokens use base ten, no leading zeroes and no plus sign.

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

Replace both failing stubs, `TestSlot_Moo2_P01ConstEnumFlags` and `TestSlot_Moo2_P01ConstEnumFlagsNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `mustPass(t, generated, driver)` with the embedded foundation and slot. The Moo driver calls `Moo2.slot_p01_const_enum_flags` with token arrays, checks the complete reply, and prints PASS after its assertions. Exercise the same function in the driver layout of foundation source, slot source and caller in one chunk. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
