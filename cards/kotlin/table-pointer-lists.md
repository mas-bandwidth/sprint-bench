---
language: kotlin
feature: table pointer lists
slot: t09-table-pointer-lists
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: f18c4f19d189209d41031b15fe933337982f4e349060585b8aebb43009d56153
canary: sprint-cards-523c54cf-26a7-4497-a782-42a61727ca86
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_t09-table-pointer-lists.go, internal/codegen/kotlin/runtime/slot_t09-table-pointer-lists.kt, internal/codegen/kotlin/slot_t09-table-pointer-lists_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T09TablePointerLists(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T09TablePointerLists(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=t09-table-pointer-lists surface=table wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitT09TablePointerLists with checked ir.Unit. Return uniquely named emitted sources and include nativeT09TablePointerLists when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§2.1,2.9,3.1. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Emit list-of-pointer traversal and stable first-encounter numbering. Verify shared elements preserve identity and the list preceding a scalar pointer determines its index.
Shared inputs: testdata/wire/tables/list_shared.bin testdata/wire/tables/list_before_pointer.bin testdata/wire/tables/fuzz-vectors/pointer_index_past_table.bin. The last is a `graphdemo` Scene wire (`tables/pointers/Graph.schema`): an Album reader meets its fields as unknown fields and still refuses it, because a pointer index in an unknown field is held to the node table too (SPEC-TABLES §6.5).
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Reject an index beyond the node table.
NegativeControl: Number the scalar pointer first and detect the index mismatch against the shared pin.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md`, `test/conformance/kotlin/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_kotlin`), runs `schema generate --lang kotlin --out emitted unit` on each target Form-1 schema unit, compiles that unit's `emitted/*.kt` into its own `trial.jar`, and invokes `trial.T09TablePointerLists` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. `params.unit` names the unit and `params.root` its root table. The units are `listdemo` (root `Album`, from `tables/lists/Shared.schema`) and a second unit the referee supplies, not in BASE, with other package, table and field names: variable tables whose fields are signed or unsigned integers of 8 to 32 bits (some with a declared default and a declared `min`/`max` range), `*T` pointer fields and `[]*T` lists, in any declaration order (a pointer field may precede the lists, one table may hold two `[]*T` fields, and a node may point onward to another node). So the emitted codec must follow the checked IR, not one schema. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The Kotlin generator checks completion using that same pointer as its key.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared scalar defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- A structurally valid field whose id the unit does not declare is skipped on `decode`, never refused (SPEC-TABLES §4).
- On refusal, emit `{"ok":false,"reason":"<class>"}` with the SPEC-TABLES class: on `decode`, `out_of_range` for an integer outside its field's declared range (§4), and `wire_damaged` for damage (the frame, the id table and its first-use order, references, canonical LEB128, repeated fields, the node table and its place, pointer indices and their targets, and the pointer graph: §3, §3.1, §4, §6.5); on `encode`, `invalid_value` for a value outside its field's declared range (§22.2).

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
