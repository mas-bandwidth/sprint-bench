---
language: c2
revision: 5
cases_sha256: 5c57c5f7b07b2c62f16d43823e62b23dfac878d57b81ce4b106df7196b80bf28
feature: table scalars
slot: t01-table-scalars
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-e9866ca8-ad80-4d6d-850f-1b1bc81099a9
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_t01-table-scalars.go, internal/codegen/c2/runtime/slot_t01-table-scalars.h, internal/codegen/c2/slot_t01-table-scalars_test.go, compiler/carries_c2_t01-table-scalars.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_T01TableScalars(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_T01TableScalars(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=t01-table-scalars surface=table wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## Scope and native entry point

Implement the codec in `internal/codegen/c2/runtime/slot_t01-table-scalars.h`. At BASE, `internal/codegen/c2/slot_t01-table-scalars.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_c2_t01-table-scalars.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_t01-table-scalars.h` in a C11 translation unit. Preserve its `C2_SLOT_T01_TABLE_SCALARS_H` include guard. Put the definition in this header with internal linkage. Include `<stddef.h>` for `size_t`.

```c
static inline const char *c2_t01_run(int argc, const char *const argv[], size_t *reply_len);
```

Give other header-local functions a `c2_t01_` prefix. Every generated unit header includes all slot headers after `c2_runtime.h`. The trial makes the pinned foundation `c2_runtime.h` available and links `c2_runtime.c`. You may use their public APIs and the C standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

## Pilot scalar table

Implement the variable (Form 1) table `t01pilot.Pilot` from `tables/t01pilot/Pilot.schema`. Its fields, in declaration order, are alpha (int16, default −7, inclusive bounds −1000 to 1000), beta (int32, default 12345, −100000 to 100000), gamma (int64, default 0, −10000000000 to 10000000000) and delta (uint16, default 400, 0 to 60000). Preserve signed multibyte values and distinguish the declared defaults from zero.

| Call tokens | Successful reply |
|---|---|
| `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` | `ok BITS HEX` |
| `decode Pilot HEX` | `ok alpha=INT beta=INT gamma=INT delta=INT` |

Keep the four named field tokens in this order. Gamma's token is exact signed decimal throughout, including magnitudes above 2^32. The outer transport represents gamma as a JSON decimal string. BITS on encode is eight times the byte length. Decode returns the four materialized fields.

Follow `docs/SPEC-TABLES.md` §§3–5, 16 and 22. The file begins with byte 01. Write each nondefault field in declaration order as a one-based ID reference (canonical unsigned LEB128), one kind byte and its little-endian storage-width value. Alpha, beta, gamma and delta use kinds 3, 4, 5 and 7 respectively. Signed fields use two's complement. A single zero reference terminates the root body. Write the distinct used field IDs as 8-byte little-endian entries in first-use order, then the number of entries as one 8-byte little-endian integer. Field IDs use FNV-1a-64 over the field name (exact unsigned multiplication modulo 2^64). Eliding a field also elides its ID if unused elsewhere. At read time resolve each reference through the file's own trailer, prefill all defaults, and validate structural bounds before indexing, allocating or placing values. A missing terminator, damaged trailer, repeated field reference, unused/duplicate ID, truncated payload or noncanonical reference gives `refuse wire_damaged`. Follow §4's range checks without clamping.

The default call `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` returns `ok 80 01000000000000000000`. A nondefault public example is `encode Pilot alpha=-7 beta=-81234 gamma=4100000003 delta=400`, which returns `ok 336 010104aec2feff0205030961f40000000000a72046959b6127766aa96b1fbd7691220200000000000000`. Check both directions, then exercise each field alone, signed extrema permitted by the schema and values distinct from the public examples. The BASE's `internal/tablewire` and `internal/tabletext` can supply an independent Go test oracle. For NegativeControl, copy a complete nondefault packet into a temporary file and remove the last trailer byte. Require `refuse wire_damaged` and verify that the intact packet still decodes to its original values. Independently duplicate an ID or change a reference beyond the trailer's count while preserving the frame length.

On decode, inspect the form byte before reading the body or trailer (§3). An empty image gives `refuse wire_damaged`. For a nonempty image, form byte 2 gives `refuse message_form_as_file` and any byte other than 1 or 2 gives `refuse newer_form`, regardless of image length. Form 1 still needs a complete body and trailer.

This exercise uses one fixed schema revision. Both sides know the four field identities, their declared wire kinds, and their declared ranges. Files from another revision that introduce unknown field identities or use an older or newer storage kind are outside the grading contract. The cited specification supplies the wire format and range rules for the four declared kinds. No schema migration, type widening, unknown-field skipping, or cross-revision conversion is required.

A writer emits fields in Pilot declaration order. A reader also accepts a different body order when the references and trailer entries follow first use in that order. On every accepted input, the reply still lists the four declared fields in Pilot order. Both endpoints belong to each field's interval. For a numeric value outside that interval, the C11 trial entry returns `refuse invalid_value` on encode (§22.2) and `refuse out_of_range` on decode (§4). This trial checks the writer's refusal through the native return pointer and reply length with assertions enabled. A non-minimal LEB128 encoding of a field reference or of the terminating zero returns `refuse wire_damaged`.

The same field can have different reference numbers in two valid files. Removing a defaulted field compacts the references for the remaining fields. Equal file lengths do not imply valid trailers: reject duplicate field identities even when the trailer count and body length are consistent.

## Public gate

Implement `TestSlot_C2_T01TableScalars` and `TestSlot_C2_T01TableScalarsNegativeControl` in `internal/codegen/c2/slot_t01-table-scalars_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `c2run(t, files, main)`, which creates a temporary directory, writes the flat file map and `main.c`, compiles under `cc -std=c11 -O1 -Wall -Werror` and returns stdout and an error. Supply `"slot_t01-table-scalars.h": runtimeStub("t01-table-scalars")`, `"c2_runtime.h": []byte(runtimeHeader)` and `"c2_runtime.c": []byte(runtimeSource)` in the map and include the slot header in the caller. Check compilation, process status, and the exact bytes of each reply. For roots with golden files, `readFixture(t, name)` reads relative to `testdata/wire`, while `repoRoot(t)` locates the module root. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_c2 -skip TestSlot_ ./internal/codegen/c2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
