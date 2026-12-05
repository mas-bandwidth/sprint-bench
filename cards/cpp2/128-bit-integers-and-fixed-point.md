---
language: cpp2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-b7a53ac1-dd32-42ce-a530-fbace8560417
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: e9db45ed96586b05180c59905ef638734819a805ee31e3670a89d3bc8de37d66
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_p05-int128-fixed.go, internal/codegen/cpp2/runtime/slot_p05-int128-fixed.hpp, internal/codegen/cpp2/slot_p05-int128-fixed_test.go, compiler/carries_cpp2_p05-int128-fixed.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

## Scope and native entry point

Implement the codec in `internal/codegen/cpp2/runtime/slot_p05-int128-fixed.hpp`. At BASE, `internal/codegen/cpp2/slot_p05-int128-fixed.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_cpp2_p05-int128-fixed.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p05-int128-fixed.hpp` in a C++20 translation unit. Preserve `#pragma once`. Define this inline function in namespace `cpp2rt` in the header. Include `<cstddef>` for `std::size_t`.

```cpp
namespace cpp2rt {
inline const char *p05_run(int argc, const char *const argv[], std::size_t *reply_len);
}
```

Scope auxiliary functions to this slot, for example `cpp2rt::p05_detail`. The foundation includes the header at global scope after closing its own `cpp2rt` namespace. The trial makes the pinned `cpp2_runtime.hpp` available. You may use its public APIs and the C++ standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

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

Implement `TestSlot_Cpp2_P05Int128Fixed` and `TestSlot_Cpp2_P05Int128FixedNegativeControl` in `internal/codegen/cpp2/slot_p05-int128-fixed_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `cpp2run(t, dir, binArgs...)`, which compiles `main.cpp` under `c++ -std=c++20 -O1 -Wall -Werror` and requires that the binary exits successfully. In `t.TempDir()`, write `[]byte(runtimeHeader)` as `cpp2_runtime.hpp`, call `stageRuntimeSlots(t, dir)` to copy the slot headers, and write a `main.cpp` that includes the slot header. For each request the caller must check the returned pointer, exact length and bytes, and exit nonzero on a mismatch. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_cpp2 -skip TestSlot_ ./internal/codegen/cpp2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
