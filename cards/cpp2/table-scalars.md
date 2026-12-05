---
language: cpp2
feature: table scalars
slot: t01-table-scalars
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 3cb509f1a2632ccc903a6779bba1e063287e3c8e11e714de977e6b22e0cc5aee
canary: sprint-cards-ac06c053-849e-4b00-b2ed-eb0eb2bbe00f
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_t01-table-scalars.go, internal/codegen/cpp2/runtime/slot_t01-table-scalars.hpp, internal/codegen/cpp2/slot_t01-table-scalars_test.go, compiler/carries_cpp2_t01-table-scalars.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_T01TableScalars(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_T01TableScalars(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=t01-table-scalars surface=table wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

## Scope and native entry point

Implement the codec in `internal/codegen/cpp2/runtime/slot_t01-table-scalars.hpp`. At BASE, `internal/codegen/cpp2/slot_t01-table-scalars.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_cpp2_t01-table-scalars.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_t01-table-scalars.hpp` in a C++20 translation unit. Preserve `#pragma once`. Define this inline function in namespace `cpp2rt` in the header. Include `<cstddef>` for `std::size_t`.

```cpp
namespace cpp2rt {
inline const char *t01_run(int argc, const char *const argv[], std::size_t *reply_len);
}
```

Scope auxiliary functions to this slot, for example `cpp2rt::t01_detail`. The foundation includes the header at global scope after closing its own `cpp2rt` namespace. The trial makes the pinned `cpp2_runtime.hpp` available. You may use its public APIs and the C++ standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

## Pilot scalar table

Implement the variable (Form 1) table `t01pilot.Pilot` from `tables/t01pilot/Pilot.schema`. Its fields, in declaration order, are alpha (int16, default −7, inclusive bounds −1000 to 1000), beta (int32, default 12345, −100000 to 100000), gamma (int64, default 0, −10000000000 to 10000000000) and delta (uint16, default 400, 0 to 60000). Preserve signed multibyte values and distinguish the declared defaults from zero.

| Call tokens | Successful reply |
|---|---|
| `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` | `ok BITS HEX` |
| `decode Pilot HEX` | `ok alpha=INT beta=INT gamma=INT delta=INT` |

Keep the four named field tokens in this order. Gamma's token is exact signed decimal throughout, including magnitudes above 2^32. The outer transport represents gamma as a JSON decimal string. BITS on encode is eight times the byte length. Decode returns the four materialized fields.

Follow `docs/SPEC-TABLES.md` §§3–5, 16 and 22. The file begins with byte 01. Write each nondefault field in declaration order as a one-based ID reference (canonical unsigned LEB128), one kind byte and its little-endian storage-width value. Alpha, beta, gamma and delta use kinds 3, 4, 5 and 7 respectively. Signed fields use two's complement. A single zero reference terminates the root body. Write the distinct used field IDs as 8-byte little-endian entries in first-use order, then the number of entries as one 8-byte little-endian integer. Field IDs use FNV-1a-64 over the field name (exact unsigned multiplication modulo 2^64). Eliding a field also elides its ID if unused elsewhere. At read time resolve each reference through the file's own trailer, prefill all defaults, and validate structural bounds before indexing, allocating or placing values. A missing terminator, damaged trailer, repeated field reference, unused/duplicate ID, truncated payload or noncanonical reference gives `refuse wire_damaged`. Follow §4's range checks without clamping.

An encode request holding a value outside its field's inclusive bounds returns `refuse invalid_value` (§22.2). A decode whose frame is sound and whose stored value lies outside its field's inclusive bounds returns `refuse out_of_range` (§4). A reader identifies each field by the ID its reference names, never by its position: it accepts the fields in any body order when the trailer's entries are in first-use order, and it reads a field stored at its declared default. A trailer whose entries are out of first-use order or whose count does not fit the image, and an image shorter than nine bytes (the empty image `-` included), give `refuse wire_damaged`. Every graded nonempty image begins with byte 01 and names only the four Pilot field IDs at their declared kinds. Unknown IDs, other kinds and kind widening are outside this card.

The default call `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` returns `ok 80 01000000000000000000`. A nondefault public example is `encode Pilot alpha=-7 beta=-81234 gamma=4100000003 delta=400`, which returns `ok 336 010104aec2feff0205030961f40000000000a72046959b6127766aa96b1fbd7691220200000000000000`. Check both directions, then exercise each field alone, signed extrema permitted by the schema and values distinct from the public examples. The BASE's `internal/tablewire` and `internal/tabletext` can supply an independent Go test oracle. For NegativeControl, copy a complete nondefault packet into a temporary file and remove the last trailer byte. Require `refuse wire_damaged` and verify that the intact packet still decodes to its original values. Independently duplicate an ID or change a reference beyond the trailer's count while preserving the frame length.

## Public gate

Implement `TestSlot_Cpp2_T01TableScalars` and `TestSlot_Cpp2_T01TableScalarsNegativeControl` in `internal/codegen/cpp2/slot_t01-table-scalars_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `cpp2run(t, dir, binArgs...)`, which compiles `main.cpp` under `c++ -std=c++20 -O1 -Wall -Werror` and requires that the binary exits successfully. In `t.TempDir()`, write `[]byte(runtimeHeader)` as `cpp2_runtime.hpp`, call `stageRuntimeSlots(t, dir)` to copy the slot headers, and write a `main.cpp` that includes the slot header. For each request the caller must check the returned pointer, exact length and bytes, and exit nonzero on a mismatch. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_cpp2 -skip TestSlot_ ./internal/codegen/cpp2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
