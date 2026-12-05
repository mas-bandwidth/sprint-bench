---
language: lua2
feature: table scalars
slot: t01-table-scalars
base: e44817ab4e08228cb2e42533e71db74a309d5bb7
revision: 6
cases_sha256: cbedc843b2a64b2f561fec811dcf4f38a4d46cb6b9c613f44ef79148d971df09
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-9d9bd8f8-1496-42c3-96d4-a9b80e353f40
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e44817ab4e08228cb2e42533e71db74a309d5bb7
PATHS: internal/codegen/lua2/slot_t01-table-scalars.go, internal/codegen/lua2/runtime/slot_t01-table-scalars.lua, internal/codegen/lua2/slot_t01-table-scalars_test.go, compiler/carries_lua2_t01-table-scalars.go
NEEDS: none
TEST: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_T01TableScalars(|NegativeControl)$" ./internal/codegen/lua2/
DONE-WHEN: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_T01TableScalars(|NegativeControl)$" ./internal/codegen/lua2/
TAGS: lang=lua2 slot=t01-table-scalars surface=table wave=secondary base_sha=e44817ab4e08228cb2e42533e71db74a309d5bb7

## Scope and native entry point

Implement the t01-table-scalars codec in `internal/codegen/lua2/runtime/slot_t01-table-scalars.lua`. Keep the prewired Go registration in `internal/codegen/lua2/slot_t01-table-scalars.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Lua 5.4.8 loads this file by itself with `loadfile(path, "t", env)`, where `env` inherits standard globals and has no `M`. Assign the callable `run(tokens)` in that environment. The foundation also splices the file into its runtime chunk with the local module table `M` in scope. Put helpers inside a `do ... end` block, use one slot-local implementation and export it as `M.slot_t01_table_scalars` in the foundation, or `run` when standalone. This keeps other slots' entry points independent. The standalone implementation has the Lua standard library available. The referee calls each export independently with the same wire contract, including default elision and directory errors.

The trial covers Pilot's four known integer fields. Encode uses the declared storage kind. On decode, a narrower integer of the same signedness is read at its wire width, sign-extended if signed, then checked against the destination field bounds (§4). Signed kinds 2, 3, 4, 5 and unsigned kinds 6, 7, 8, 9 denote 1, 2, 4, 8 bytes respectively. First check the field's wire kind against the closed set in §3. An unrecognized or reserved kind gives `wire_damaged` for either a named or an unnamed field. A recognized integer kind that is wider or differently signed gives `kind_mismatch` for a named field, even when the value fits. On encode, a value outside a declared bound gives `refuse invalid_value` (§22.2). On decode, a wire value outside the reader's bound gives `refuse out_of_range` (§4). Both endpoints are inclusive. For this scalar trial, a removed field can carry an integer or a null pointer index. Skip its payload according to the wire kind. A null pointer index in an unknown field (kind 17) occupies one canonical unsigned LEB128; no referent is present. Enum and aggregate payloads, non-null pointers and graph traversal are outside this trial.

Inspect the first byte before the body or trailer (§3). Form 1 selects this codec. Form 2 gives `message_form_as_file`; every other present form gives `newer_form`. This applies even if the entire input is one byte. At this slot's ASCII interface an empty image or an incomplete form-1 directory gives `wire_damaged`.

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

## Public gate

Replace both failing stubs, `TestSlot_Lua2_T01TableScalars` and `TestSlot_Lua2_T01TableScalarsNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `lua2run(t, dir)` with a `driver.lua` in `t.TempDir()`. Exercise the standalone entry in a fresh load environment and `buildRuntime()`'s exported module function `slot_t01_table_scalars` on the same positive and refusal inputs. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_lua2 -skip TestSlot_ ./internal/codegen/lua2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
