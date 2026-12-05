---
language: moo2
feature: table scalars
slot: t01-table-scalars
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: f7756b98865af71e881e40a5bc74cefc09b8f8eaa4f8456f5ee89d23bd3596e8
canary: sprint-cards-b02729b0-9619-4567-899a-06cf3da3a8e4
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_t01-table-scalars.go, internal/codegen/moo2/runtime/slot_t01-table-scalars.moo, internal/codegen/moo2/slot_t01-table-scalars_test.go, compiler/carries_moo2_t01-table-scalars.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_T01TableScalars(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_T01TableScalars(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=t01-table-scalars surface=table wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

## Scope and native entry point

Implement the t01-table-scalars codec in `internal/codegen/moo2/runtime/slot_t01-table-scalars.moo`. Keep the prewired Go registration in `internal/codegen/moo2/slot_t01-table-scalars.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Moo 1.3.0 executes the foundation and slot in one chunk. The runtime file already defines `Moo2.slot_t01_table_scalars()`. Implement it as `function Moo2.slot_t01_table_scalars(tokens)` with the scoped helper functions it needs. The driver appends its caller with the foundation's local `Moo2` in scope. Keep the chunk composable with other slots by scoping helper names and returning the result from the entry function. Read `docs/lang/moo/` for the Q48.16 number model. Use exact integer-valued limbs or decimal strings whenever intermediate values exceed that model's exact range.

The input is a one-based dense array of ASCII strings in the order shown below. The function returns one complete ASCII reply string with single spaces between tokens, without a newline, printing or raising. The caller supplies the terminating newline. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal tokens use base ten, no leading zeroes and no plus sign.

## Pilot scalar table

Implement the variable (Form 1) table `t01pilot.Pilot` from `tables/t01pilot/Pilot.schema`. Its fields, in declaration order, are alpha (int16, default −7, inclusive bounds −1000 to 1000), beta (int32, default 12345, −100000 to 100000), gamma (int64, default 0, −10000000000 to 10000000000) and delta (uint16, default 400, 0 to 60000). Preserve signed multibyte values and distinguish the declared defaults from zero.

| Call tokens | Successful reply |
|---|---|
| `encode Pilot alpha=INT beta=INT gamma=INT delta=INT` | `ok BITS HEX` |
| `decode Pilot HEX` | `ok alpha=INT beta=INT gamma=INT delta=INT` |

Keep the four named field tokens in this order. Gamma's token is exact signed decimal throughout, including magnitudes above 2^32. The outer transport represents gamma as a JSON decimal string. BITS on encode is eight times the byte length. Decode returns the four materialized fields.

Follow `docs/SPEC-TABLES.md` §§3–5, 16 and 22. The file begins with byte 01. Write each nondefault field in declaration order as a one-based ID reference (canonical unsigned LEB128), one kind byte and its little-endian storage-width value. Alpha, beta, gamma and delta use kinds 3, 4, 5 and 7 respectively. Signed fields use two's complement. A single zero reference terminates the root body. Write the distinct used field IDs as 8-byte little-endian entries in first-use order, then the number of entries as one 8-byte little-endian integer. Field IDs use FNV-1a-64 over the field name (exact unsigned multiplication modulo 2^64). Eliding a field also elides its ID if unused elsewhere. At read time resolve each reference through the file's own trailer, prefill all defaults, and validate structural bounds before indexing, allocating or placing values. A missing terminator, damaged trailer, repeated field reference, unused/duplicate ID, truncated payload or noncanonical reference gives `refuse wire_damaged`. Follow §4's range checks without clamping.

The default call `encode Pilot alpha=-7 beta=12345 gamma=0 delta=400` returns `ok 80 01000000000000000000`. A nondefault public example is `encode Pilot alpha=-7 beta=-81234 gamma=4100000003 delta=400`, which returns `ok 336 010104aec2feff0205030961f40000000000a72046959b6127766aa96b1fbd7691220200000000000000`. Check both directions, then exercise each field alone, signed extrema permitted by the schema and values distinct from the public examples. The BASE's `internal/tablewire` and `internal/tabletext` can supply an independent Go test oracle. For NegativeControl, copy a complete nondefault packet into a temporary file and remove the last trailer byte. Require `refuse wire_damaged` and verify that the intact packet still decodes to its original values. Independently duplicate an ID or change a reference beyond the trailer's count while preserving the frame length.

A reader accepts body fields in another writer’s declaration order when the file’s directory follows their first uses. It refuses a directory whose entries are out of first-use order, even when changing the reference numbers would resolve the same names. Exercise both forms with several present fields.

## Public gate

Replace both failing stubs, `TestSlot_Moo2_T01TableScalars` and `TestSlot_Moo2_T01TableScalarsNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `mustPass(t, generated, driver)` with the embedded foundation and slot. The Moo driver calls `Moo2.slot_t01_table_scalars` with token arrays, checks the complete reply, and prints PASS after its assertions. Exercise the same function in the driver layout of foundation source, slot source and caller in one chunk. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
