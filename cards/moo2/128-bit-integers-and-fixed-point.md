---
language: moo2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
revision: 4
canary: sprint-cards-c834925d-ac5b-4a3e-973b-12ca493d4306
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 86c95d4f972e57c3c7522f56140c59cef243132ec8e68266784c439a2b68f1a5
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p05-int128-fixed.go, internal/codegen/moo2/runtime/slot_p05-int128-fixed.moo, internal/codegen/moo2/slot_p05-int128-fixed_test.go, compiler/carries_moo2_p05-int128-fixed.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

## Scope and native entry point

Implement the p05-int128-fixed codec in `internal/codegen/moo2/runtime/slot_p05-int128-fixed.moo`. Keep the prewired Go registration in `internal/codegen/moo2/slot_p05-int128-fixed.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Moo 1.3.0 executes the foundation and slot in one chunk. The runtime file already defines `Moo2.slot_p05_int128_fixed()`. Implement it as `function Moo2.slot_p05_int128_fixed(tokens)` with the scoped helper functions it needs. The driver appends its caller with the foundation's local `Moo2` in scope. Keep the chunk composable with other slots by scoping helper names and returning the result from the entry function. Read `docs/lang/moo/` for the Q48.16 number model. Use exact integer-valued limbs or decimal strings whenever intermediate values exceed that model's exact range.

The input is a one-based dense array of ASCII strings in the order shown below. The function returns one complete ASCII reply string with single spaces between tokens, without a newline, printing or raising. The caller supplies the terminating newline. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal tokens use base ten, no leading zeroes and no plus sign.

## One-field wide-integer packets

Implement bare uint128, ranged signed int128, signed fixed and unsigned fixed using `docs/SPEC.md` §§4.3 and 4.6 and `docs/PACKET-WIRE-ALGORITHM.md` §§1–3. Each request contains one complete packet beginning at bit zero.

| Layout | Token array in order |
|---|---|
| Bare unsigned 128-bit | `OP uint128 ARG` |
| Ranged signed 128-bit | `OP int128 MIN MAX ARG` |
| Signed fixed point | `OP fixed I F MIN MAX ARG` |
| Unsigned fixed point | `OP ufixed I F MIN MAX ARG` |

For encode, ARG is the canonical decimal integer or fixed raw scaled integer. Return `ok BITS HEX`. For decode, ARG is HEX and the reply is `ok BITS INTEGER`, with an exact canonical decimal integer. BITS counts logical field bits before terminal padding.

A bare uint128 occupies 128 bits, low 64-bit half first. Ranged int128 stores the unsigned offset from MIN in the bit length of MAX minus MIN. Compute the span and the offset without signed overflow, including ranges crossing zero. In Q I.F, I+F selects the native storage width (8, 16, 32, 64 or 128). For `fixed`, I includes the sign bit. MIN and MAX are inclusive whole-unit bounds. Shift both by F to get the allowed raw interval. Encode raw minus raw_min in the bit length of raw_max minus raw_min, least significant 32-bit group first. If MIN equals MAX this costs zero bits and the reader materializes the unique raw value. Final unused high bits are zero. Preserve exactness through decimal parsing, comparisons, arithmetic, bit grouping and formatting across all 128 bits.

Emit `refuse invalid_value` for writes outside the field domain: an int128 ARG below MIN or above MAX, a uint128 ARG below zero or above 2^128 - 1, a fixed raw ARG outside the allowed raw interval. The encode ARG is handed to the entry function as the decimal token itself, an ASCII string of any length, so `encode uint128 -1` and `encode uint128 340282366920938463463374607431768211456` (2^128, a 129-bit value) are both complete requests and both reply `refuse invalid_value`. Never wrap, clamp or truncate. Emit `refuse value_out_of_range` for a read offset beyond the declared span, `refuse past_end` for a short packet, `refuse trailing_data` for a whole extra byte and `refuse nonzero_padding` for a nonzero terminal partial byte's unused bits. Perform END after the field: the field read comes first, so `past_end` and then `value_out_of_range` win over the end checks; END then refuses a whole byte left after the field as `trailing_data` before it checks the final byte's unused bits for `nonzero_padding`.

Replay the public single-field records in `third_party/serialize.py/conformance/uint128.txt`, `third_party/serialize.py/conformance/int128.txt` and `third_party/serialize.py/conformance/fixed.txt`. Read the bytes, consumed counts and verdicts from the files. Convert any hexadecimal integer literal in the corpus to an exact decimal token in the Go test harness. A writer-canonical record must reproduce its bytes. Include an unsigned fixed declaration, two unequal 64-bit lanes, a full-width uint128, and an equal-bound fixed declaration. For example, `encode fixed 8 8 -100 100 -832` gives `ok 16 c060`; `decode ufixed 8 8 2 2 -` gives `ok 0 512`.

For NegativeControl, start with the accepted Q8.8 upper endpoint from fixed.txt. In a temporary copy increase its encoded offset by one, keeping its width and total length. Require `refuse value_out_of_range` and keep the unmodified endpoint accepted. Also truncate an asymmetric 16-byte uint128 packet mid-group and require `refuse past_end`. Removing the offset check must turn the first assertion red.

## Public gate

Replace both failing stubs, `TestSlot_Moo2_P05Int128Fixed` and `TestSlot_Moo2_P05Int128FixedNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `mustPass(t, generated, driver)` with the embedded foundation and slot. The Moo driver calls `Moo2.slot_p05_int128_fixed` with token arrays, checks the complete reply, and prints PASS after its assertions. Exercise the same function in the driver layout of foundation source, slot source and caller in one chunk. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
