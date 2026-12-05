---
language: kotlin
feature: block form
slot: f03-block-form
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-85d655e3-2008-4afe-a6fd-39ae7a034745
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 2
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_f03-block-form.go, internal/codegen/kotlin/runtime/slot_f03-block-form.kt, internal/codegen/kotlin/slot_f03-block-form_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_F03BlockForm(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_F03BlockForm(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=f03-block-form surface=fixed wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitF03BlockForm with checked ir.Unit. Return uniquely named emitted sources and include nativeF03BlockForm when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§19.1–19.4. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Emit a little-endian block view using ir.Blocks(unit) for PaddedFrame and PaddedRow. Use the projection's marker and stamp as header-independent value checks. Read row 1 through the block array base and compiled stride and check its tag and id against the dump. Write the scalar fields into a copy and compare bytes.
Shared inputs: tables/block/Padded.schema testdata/wire/tables/block_padded.bin testdata/conformance/tables/block/block_padded.dump.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Refuse an out-of-extent stride or row base before field access.
NegativeControl: Replace the compiled row stride with a packed stride and detect a wrong row-1 tag or id.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC BLOCK-FORM TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md`, `test/conformance/kotlin/trial-driver`, `docs/SPEC-TABLES.md` §§19.1–19.4, and `testdata/conformance/tables/block/block_padded.dump`.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_kotlin`), runs `schema generate --lang kotlin --out emitted unit` on the public block schema unit: `tables/block/Padded.schema`, `tables/block/Render.schema` and `tables/block/schema.lock` generated together (`params: {"unit":"blockdemo","root":"PaddedFrame"}`, `PaddedFrame` from `Padded.schema`), compiles `emitted/*.kt` (plus any `emitted/*.java`) into `trial.jar`, and invokes `trial.F03BlockForm` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f03-block-form","op":"decode","params":{"unit":"blockdemo","root":"PaddedFrame"},"input":{"bytes":"<lowercase hex>"}}`). For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The generator checks completion using that same pointer.
- Validate the Form-4 block header, magic/version, layout/schema digest, projection extent, row array base/count/stride/bounds, and field invariants (`SPEC-TABLES` §§19.1–19.4). On valid input, emit `{"ok":true,"value":{"dump":"<canonical block dump with trailing \n>"}}` matching the exact formatting of `testdata/conformance/tables/block/block_padded.dump`. On layout/header/bounds/field refusal, emit `{"ok":false,"reason":"bad_layout"}`.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
