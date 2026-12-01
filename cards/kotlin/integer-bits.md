---
language: kotlin
feature: integer bits
slot: p02-int-bits
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-54a297e5-4f4a-47e4-8685-1be99e61e010
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_p02-int-bits.go, internal/codegen/kotlin/runtime/slot_p02-int-bits.kt, internal/codegen/kotlin/slot_p02-int-bits_test.go
NEEDS: none
TEST: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 JUNIT_CONSOLE=/opt/nova/sdk/junit-6.1.3/junit-platform-console-standalone-6.1.3.jar go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_P02IntBits(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 JUNIT_CONSOLE=/opt/nova/sdk/junit-6.1.3/junit-platform-console-standalone-6.1.3.jar go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_P02IntBits(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=p02-int-bits surface=packet wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitP02IntBits with checked ir.Unit. Return uniquely named emitted sources and include nativeP02IntBits when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC §4.3; PACKET-WIRE-ALGORITHM §§1.1,1.4,2.4. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional. Implement packet fields as the LSB-first bit stream in docs/SPEC.md §4.3 and docs/PACKET-WIRE-ALGORITHM.md. Use docs/PACKET-WIRE-ALGORITHM.md §6 for the byte and logical bit-count oracle: testdata/wire/probebits.bin and probebits.bits, plus exact.bin, trailing.bin and padding.bin under testdata/wire/packet-end/. Use the slot-specific vectors below to prove this feature.

THE TASK
Generate unsigned scalar and bits fields together for ProbeBits. Check its 9-, 33-, 64-, 32- and 64-bit values, all 202 logical bits and canonical bytes.
Shared inputs: examples/Wire.schema testdata/wire/probebits.bin testdata/wire/probebits.bits.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Truncate at the last field and require refusal.
NegativeControl: Reverse the two 32-bit words of the wide field and detect the wrong decoded value.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md` and `test/conformance/kotlin/trial-driver`.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_kotlin`), runs `schema generate --lang kotlin --out emitted unit` on a generated `package trial` unit containing `type ProbeBits { small bits(9); boundary bits(33); wide bits(64); sensor uint32 | min = 0, max = 4294967295; nonce uint64 | min = 0, max = 18446744073709551615 }`, compiles `emitted/*.kt` into `trial.jar`, and invokes `trial.P02IntBits` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"p02-int-bits","op":"decode"|"encode","params":...,"input":...}`), expecting one JSON line on stdout.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; consume the whole 202-bit (26-byte) packet including final zero-padding verification and emit `{"ok":true,"value":{"bits9":"<dec>","bits33":"<dec>","bits64":"<dec>","uint32":"<dec>","uint64":"<dec>"}}` (mapping `small, boundary, wide, sensor, nonce` in declaration order).
- On `encode`, `input` has those five decimal-string fields; emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":202}}`.
- Emit `{"ok":false,"reason":"wire"}` on truncated/trailing/nonzero-padded wire input and `{"ok":false,"reason":"range"}` on an encoder argument outside its declared width.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
