---
language: kotlin
feature: table fixed and counted arrays
slot: t07-table-fixed-counted-arrays
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: ed733eb0472f94f80447d06f1b07d0691252055aa74020df8550e5fd2e39554f
canary: sprint-cards-fc99ab55-b375-4c57-9001-0790b0ad2fa3
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_t07-table-fixed-counted-arrays.go, internal/codegen/kotlin/runtime/slot_t07-table-fixed-counted-arrays.kt, internal/codegen/kotlin/slot_t07-table-fixed-counted-arrays_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=t07-table-fixed-counted-arrays surface=table wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitT07TableFixedCountedArrays with checked ir.Unit. Return uniquely named emitted sources and include nativeT07TableFixedCountedArrays when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§2,3,22. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Generate fixed/count-limited array shape and count validation for the variable (Form-1) table form. Verify declared minimum, maximum, and used element count. The scope is a table of integer scalars with a fixed `[N]T` and a counted `[Min..N]T` array of them, as `tables/t07pilot/Basket.schema` declares (`items [2..4]int32`, `slots [3]int16`, `label int32 = 1`). Unions, pointers, text and the fixed form belong to other slots and are not needed here.
Shared input: tables/t07pilot/Basket.schema.
Public vector: the Basket `{"items":[111,222],"slots":[5,-6,7],"label":9}` is the Form-1 file `01010e0a04026f000000de000000020e0803030500faff0700030409000000006f2c414fbf84783e4656eeb16b2e8ce63d62cb8fecfcf7390300000000000000`; the same file with `items` holding the one element 111, `01010e0604016f000000020e0803030500faff0700030409000000006f2c414fbf84783e4656eeb16b2e8ce63d62cb8fecfcf7390300000000000000`, is refused `count_over_bound`.
Positive: compare native decoded field values and canonical re-encoding with the public vector and with values of your own at each count bound. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Reject a below-minimum count and a truncated array body.
NegativeControl: Treat the minimum count as zero and detect the changed acceptance at the lower boundary.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read the schema from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md`, `test/conformance/kotlin/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_kotlin`), runs `schema generate --lang kotlin --out emitted unit` on the target Form-1 schema unit (`params`: `{"unit":"t07pilot","root":"Basket"}` from `tables/t07pilot/Basket.schema`), compiles `emitted/*.kt` into `trial.jar`, and invokes `trial.T07TableFixedCountedArrays` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The Kotlin generator checks completion using that same pointer as its key, so `Generate` succeeds on table units.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; all three fields are present, `label` and every element a JSON number; a field absent from the file reads at its birth value: `items` as its minimum count of zeros, `slots` as zeros, `label` as its declared default). A field stored at its birth value still reads. A structurally valid field whose id the table does not declare (an unknown field) is skipped by its length and the rest of the file reads (§4); it is never refused. A fixed array whose wire count is below its extent keeps its tail at the defaults (§3, array elements).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, emit `{"ok":false,"reason":"<class>"}`. On `decode`, the SPEC-TABLES §4 refusal classes: `count_over_bound` for a wire count outside the array's declared shape (a counted array below its minimum or above its maximum, a fixed array above its extent) in an otherwise well-formed file, and `wire_damaged` for damaged framing (a truncated file, a length or count its body cannot hold, a byte no field claims, a non-minimal LEB128). On `encode`, `invalid_value` (§22.2) for a value outside its field's domain: an input array whose length is outside the declared shape, or an element or `label` outside its integer type. Every refused input of the referee has exactly one of these faults.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
