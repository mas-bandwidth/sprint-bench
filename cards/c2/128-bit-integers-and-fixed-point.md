---
language: c2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-d213428a-786c-4f56-9c49-bc81c828931f
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 86c95d4f972e57c3c7522f56140c59cef243132ec8e68266784c439a2b68f1a5
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_p05-int128-fixed.go, internal/codegen/c2/runtime/slot_p05-int128-fixed.h, internal/codegen/c2/slot_p05-int128-fixed_test.go, compiler/carries_c2_p05-int128-fixed.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## Scope and native entry point

Implement the codec in `internal/codegen/c2/runtime/slot_p05-int128-fixed.h`. At BASE, `internal/codegen/c2/slot_p05-int128-fixed.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_c2_p05-int128-fixed.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_p05-int128-fixed.h` in a C11 translation unit. Preserve its `C2_SLOT_P05_INT128_FIXED_H` include guard. Put the definition in this header with internal linkage. Include `<stddef.h>` for `size_t`.

```c
static inline const char *c2_p05_run(int argc, const char *const argv[], size_t *reply_len);
```

Give other header-local functions a `c2_p05_` prefix. Every generated unit header includes all slot headers after `c2_runtime.h`. The trial makes the pinned foundation `c2_runtime.h` available and links `c2_runtime.c`. You may use their public APIs and the C standard library.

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

Implement `TestSlot_C2_P05Int128Fixed` and `TestSlot_C2_P05Int128FixedNegativeControl` in `internal/codegen/c2/slot_p05-int128-fixed_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `c2run(t, files, main)`, which creates a temporary directory, writes the flat file map and `main.c`, compiles under `cc -std=c11 -O1 -Wall -Werror` and returns stdout and an error. Supply `"slot_p05-int128-fixed.h": runtimeStub("p05-int128-fixed")`, `"c2_runtime.h": []byte(runtimeHeader)` and `"c2_runtime.c": []byte(runtimeSource)` in the map and include the slot header in the caller. Check compilation, process status, and the exact bytes of each reply. For roots with golden files, `readFixture(t, name)` reads relative to `testdata/wire`, while `repoRoot(t)` locates the module root. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_c2 -skip TestSlot_ ./internal/codegen/c2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
