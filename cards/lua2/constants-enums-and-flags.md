---
language: lua2
feature: constants enums and flags
slot: p01-const-enum-flags
base: e44817ab4e08228cb2e42533e71db74a309d5bb7
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: ecc8f9f9d9dd5d203fdd788f5e6f2abcb2c6ef450857ecc7d6843f13d4af3bac
canary: sprint-cards-e4cdc03e-4094-45d0-8010-c1f85dce4275
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e44817ab4e08228cb2e42533e71db74a309d5bb7
PATHS: internal/codegen/lua2/slot_p01-const-enum-flags.go, internal/codegen/lua2/runtime/slot_p01-const-enum-flags.lua, internal/codegen/lua2/slot_p01-const-enum-flags_test.go, compiler/carries_lua2_p01-const-enum-flags.go
NEEDS: none
TEST: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/lua2/
DONE-WHEN: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/lua2/
TAGS: lang=lua2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=e44817ab4e08228cb2e42533e71db74a309d5bb7

## Scope and native entry point

Implement the p01-const-enum-flags codec in `internal/codegen/lua2/runtime/slot_p01-const-enum-flags.lua`. Keep the prewired Go registration in `internal/codegen/lua2/slot_p01-const-enum-flags.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Lua 5.4.8 loads this file by itself with `loadfile(path, "t", env)`, where `env` inherits standard globals and has no `M`. Assign the callable `run(tokens)` in that environment. The foundation also splices the file into its runtime chunk with the local module table `M` in scope. Put helpers inside a `do ... end` block, use one slot-local implementation and export it as `M.slot_p01_const_enum_flags` in the foundation, or `run` when standalone. This keeps other slots' entry points independent. The standalone implementation has the Lua standard library available.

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

Replace both failing stubs, `TestSlot_Lua2_P01ConstEnumFlags` and `TestSlot_Lua2_P01ConstEnumFlagsNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `lua2run(t, dir)` with a `driver.lua` in `t.TempDir()`. Exercise the standalone entry in a fresh load environment and `buildRuntime()`'s exported module function `slot_p01_const_enum_flags` on the same positive and refusal inputs. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_lua2 -skip TestSlot_ ./internal/codegen/lua2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
