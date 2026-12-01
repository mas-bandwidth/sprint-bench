---
language: kotlin
feature: floats and compressed floats
slot: p04-floats-compressed
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-d63a1976-907c-4e26-a69b-287d63561b6c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_p04-floats-compressed.go, internal/codegen/kotlin/runtime/slot_p04-floats-compressed.kt, internal/codegen/kotlin/slot_p04-floats-compressed_test.go
NEEDS: none
TEST: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 JUNIT_CONSOLE=/opt/nova/sdk/junit-6.1.3/junit-platform-console-standalone-6.1.3.jar go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 JUNIT_CONSOLE=/opt/nova/sdk/junit-6.1.3/junit-platform-console-standalone-6.1.3.jar go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=p04-floats-compressed surface=packet wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitP04FloatsCompressed with checked ir.Unit. Return uniquely named emitted sources and include nativeP04FloatsCompressed when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC §4.3; PACKET-WIRE-ALGORITHM §§2.5,3.4. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional. Implement packet fields as the LSB-first bit stream in docs/SPEC.md §4.3 and docs/PACKET-WIRE-ALGORITHM.md. Use docs/PACKET-WIRE-ALGORITHM.md §6 for the byte and logical bit-count oracle: testdata/wire/probebits.bin and probebits.bits, plus exact.bin, trailing.bin and padding.bin under testdata/wire/packet-end/. Use the slot-specific vectors below to prove this feature.

THE TASK
Emit binary32 compressed scalars using the IR bounds and steps. Verify both exact endpoint encodings and decode/encode stability for an interior step.
Shared inputs: test/packet-cfloat-endpoints/PacketRatio.schema test/packet-cfloat-endpoints/ratio-endpoints.txt test/packet-write-cfloat/cases.txt.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Apply the shared writer matrix to NaN and out-of-range values.
NegativeControl: Shift the maximum endpoint by one quantum and detect the incorrect packet byte.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md` and `test/conformance/kotlin/trial-driver`.
- The trial harness runs `schema generate --lang kotlin --out emitted unit` on `package trial` declaring `type Float32 { value float32 }`, `type Float64 { value float64 }`, and `type Compressed { value float32 | min = 0, max = 10, resolution = 0.1 }`, compiles `emitted/*.kt`, and invokes `trial.P04FloatsCompressed` with one JSON line on stdin.
- `params` is `{"layout":"float32"}`, `{"layout":"float64"}`, or `{"layout":"compressed_float","min":"0","max":"10","resolution":"0.1"}`.
- For `float32` / `float64`: `decode` takes `input: {"bytes":"<lowercase wire hex>"}` and outputs `{"ok":true,"value":{"bits":"<lowercase 8- or 16-hex IEEE-754 raw bits>"}}` (preserving `-0.0` and subnormals); `encode` takes `input: {"bits":"<lowercase 8- or 16-hex IEEE-754 raw bits>"}` and outputs `{"ok":true,"value":{"bytes":"<lowercase wire hex>","bits":32|64}}`. NaN or Infinity on either `decode` or `encode` returns `{"ok":false,"reason":"non_finite_float"}`; truncated or nonzero-padded packet wire returns `{"ok":false,"reason":"wire"}`.
- For `compressed_float`: `decode` takes `input: {"bytes":"<lowercase wire hex>"}` and outputs `{"ok":true,"value":{"integer":"<decimal step index>","bits":<bit width>}}`; `encode` takes `input: {"integer":"<decimal step index>"}` and outputs `{"ok":true,"value":{"bytes":"<lowercase wire hex>","bits":<bit width>}}`. Step index above step count on either `decode` or `encode` returns `{"ok":false,"reason":"compressed_above_steps"}`; truncated/malformed packet wire returns `{"ok":false,"reason":"wire"}`.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
