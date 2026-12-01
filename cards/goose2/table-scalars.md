---
language: goose2
feature: table scalars
slot: t01-table-scalars
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-f229a7eb-1381-4415-969c-b290c58cce87
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_t01-table-scalars.go, internal/codegen/goose2/runtime/slot_t01-table-scalars.goose, internal/codegen/goose2/slot_t01-table-scalars_test.go, compiler/carries_goose2_t01-table-scalars.go
NEEDS: none
TEST: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_T01TableScalars(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_T01TableScalars(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=t01-table-scalars surface=table wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## Native table slot

Implement the codec in `internal/codegen/goose2/runtime/slot_t01-table-scalars.goose` for the pinned Goose v2026.2 compiler. The slot at BASE is a comment-only source file. The Go file `internal/codegen/goose2/slot_t01-table-scalars.go` registers `registerSlot("t01-table-scalars")`. Its signature only registers the slot name. The shared emitter is outside PATHS and does not call a slot emission function. Retain the registration. The compiler carry file `compiler/carries_goose2_t01-table-scalars.go` governs whole-generator eligibility. This card proves the native slot directly.

The driver stages the slot under the local module filename `t01.goose` and imports it with `import .t01;`. Define the following unqualified function.

```goose
fn t01_run(tokens: u8[:][:], reply: u8[>..]&) -> bool
```

The input is a zero-based slice of borrowed ASCII byte slices. The first word is the operation. Each following word is one complete token from the contract below. The caller passes an empty growable byte array for the reply. Append exactly one printable ASCII reply using single spaces. Return `true` for both success and a protocol refusal. A `false` return signals transport failure. The driver writes the output newline. The function supplies no newline, embedded NUL or separate stdout text.

The standalone module has the standard library available. The foundation also appends this file after its core and other slot declarations in `goose2.Runtime()`, under `namespace goose2;`. Keep the module self-contained, omit a namespace declaration and prefix all slot-defined names with `t01_`. Foundation procedures such as `name_id`, `leb128_decode` and `varfile_body` in `internal/codegen/goose2/runtime.go` illustrate the public wire rules; their declarations are absent when the driver imports the standalone slot. The standard language reference is `docs/lang/goose/goose_spec.md`.

HEX uses two lowercase digits per octet, with `-` for an empty image. Integers use signed decimal with no leading zeroes or plus sign.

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

The prewired `TestSlot_Goose2_T01TableScalars` and `TestSlot_Goose2_T01TableScalarsNegativeControl` are in `internal/codegen/goose2/slot_t01-table-scalars_test.go`. Preserve the build tag `schema_leg_goose2` and use `package goose2_test` to access the foundation's external test helpers. `goose2run(t, files, main)` writes the supplied flat filename-to-bytes map plus the complete `goose2.goose` runtime into a temporary directory, executes the indicated Goose program, and returns stdout. The Go test runs in the package directory. Read `runtime/slot_t01-table-scalars.goose` there and stage its bytes as `t01.goose`.

Run a native caller that imports `.t01` and calls `t01_run` with real token slices. Run a second caller using `import goose2;` and `goose2::t01_run` so the appended slot also compiles and behaves correctly. Assert the boolean, exact reply bytes and length for a documented acceptance and refusal in both forms. Run the positive and mutation checks above against the standalone entry point. Use independent expected results, preserve `t.Parallel()` and keep fixture copies in `t.TempDir()`. A compile error, runtime failure or missing assertion is a test failure.

Run the exact DONE-WHEN command and the foundation regression suite with the same Goose toolchain environment and `go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`. Report the base failure, changed paths, final output and exit statuses. Use technical descriptions in public text.
