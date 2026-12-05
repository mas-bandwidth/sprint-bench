---
language: kotlin
feature: table by-value pointers
slot: t06-table-by-value-pointers
revision: 3
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-e6282f71-4343-408a-893d-12c1f8fd385c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: ad21b5c584619302a92fb4c6c30d3b1d7f4e422eb46803662fcf698c89f54d9b
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_t06-table-by-value-pointers.go, internal/codegen/kotlin/runtime/slot_t06-table-by-value-pointers.kt, internal/codegen/kotlin/slot_t06-table-by-value-pointers_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T06TableByValuePointers(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T06TableByValuePointers(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=t06-table-by-value-pointers surface=table wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitT06TableByValuePointers with checked ir.Unit. Return uniquely named emitted sources and include nativeT06TableByValuePointers when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§2.1,3.1. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Emit pointer-index resolution with null, by-value field storage and shared pointed-to identity. Check the alias relation and canonical indices in the graph fixture.
The generator is also run against an independently compiled graphdemo unit with the same declaration names whose Scene and ListNode declare their fields in another order (Scene's alias before head, so the pre-order walk changes), with different integer kinds, ranges and defaults and narrower text bounds. Derive field order, kinds, bounds, elided values and the walk from the checked declaration. Both declarations use the same package, root, field names and trial entry point. The request carries the values to encode or the bytes to decode. It carries no schema description.
Shared inputs: testdata/wire/tables/graph_shared.bin testdata/wire/tables/graph_empty.bin testdata/wire/pointer-target-type/MANIFEST.tsv.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Use a wrong-target-type case and its accepted twin from the supplied manifest.
NegativeControl: Clone each resolved node and detect the broken alias relation even though values match.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md`, `test/conformance/kotlin/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_kotlin`), runs `schema generate --lang kotlin --out emitted unit` on the target Form-1 schema unit (`params`: `{"unit":"graphdemo","root":"Scene"}`: a one-file unit `Graph.schema` holding `tables/pointers/Graph.schema` from its start through `table Scene` (`ListNode`, `TreeNode`, `Layer`, `Scene`), without the later `Tier`, `Depot` and `Album`), compiles `emitted/*.kt` into `trial.jar`, and invokes `trial.T06TableByValuePointers` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The generator checks completion using that same pointer.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared scalar defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, emit `{"ok":false,"reason":"<class>"}` using SPEC-TABLES §4 refusal classes (`blob_shared`, `wire_damaged`).

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
