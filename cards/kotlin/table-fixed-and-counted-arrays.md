---
language: kotlin
feature: table fixed and counted arrays
slot: t07-table-fixed-counted-arrays
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-fc99ab55-b375-4c57-9001-0790b0ad2fa3
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_t07-table-fixed-counted-arrays.go, internal/codegen/kotlin/runtime/slot_t07-table-fixed-counted-arrays.kt, internal/codegen/kotlin/slot_t07-table-fixed-counted-arrays_test.go
NEEDS: none
TEST: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 JUNIT_CONSOLE=/opt/nova/sdk/junit-6.1.3/junit-platform-console-standalone-6.1.3.jar go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 JUNIT_CONSOLE=/opt/nova/sdk/junit-6.1.3/junit-platform-console-standalone-6.1.3.jar go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=t07-table-fixed-counted-arrays surface=table wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitT07TableFixedCountedArrays with checked ir.Unit. Return uniquely named emitted sources and include nativeT07TableFixedCountedArrays when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§2,3,22. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Generate fixed/count-limited array shape and count validation. Verify declared minimum, maximum, and used element count against the named witnesses and their manifest verdicts.
Shared inputs: testdata/conformance/feature-witnesses/counted-minimum-shapes testdata/conformance/tables/wire/armmin_fix_count_1.bin testdata/conformance/tables/wire/armmin_fix_count_0.bin.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Reject the below-minimum or truncated body specified by the witness.
NegativeControl: Treat the minimum count as zero and detect the changed acceptance at the lower boundary.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md`, `test/conformance/kotlin/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_kotlin`), runs `schema generate --lang kotlin --out emitted unit` on the target Form-1 schema unit (`params`: `{"unit":"streamdemo","root":"Feed"}` from `tables/stream/Stream.schema` and `{"unit":"t07pilot","root":"Basket"}` from `tables/t07pilot/Basket.schema`), compiles `emitted/*.kt` into `trial.jar`, and invokes `trial.T07TableFixedCountedArrays` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. Mark handled `ir.Table` declarations in `feature.Output.Complete` so `Generate` succeeds on table units.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared scalar defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, emit `{"ok":false,"reason":"<class>"}` using SPEC-TABLES §4 refusal classes (`count_over_bound`, `wire_damaged`).

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
