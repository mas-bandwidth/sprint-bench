---
language: scala
feature: integer bits
slot: p02-int-bits
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 4720f652fe89d8e92f398fced3082d5bd6d849303d3eea94e6483bbba4888b3d
canary: sprint-cards-52f43ea3-988f-4513-be2b-cc4e70c45508
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_P02IntBits.go, internal/codegen/scala/runtime/slot_P02IntBits.scala, internal/codegen/scala/slot_P02IntBits_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P02IntBits(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P02IntBits(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=p02-int-bits surface=packet wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitP02IntBits with checked ir.Unit. Return uniquely named emitted sources and include nativeP02IntBits when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC §4.3; PACKET-WIRE-ALGORITHM §§1.1,1.4,2.4. Use the packet fixtures named below. The packet-end README describes a separate three-bit schema for the exact-length and terminal-padding checks. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional. Implement packet fields as the LSB-first bit stream in docs/SPEC.md §4.3 and docs/PACKET-WIRE-ALGORITHM.md. Use docs/PACKET-WIRE-ALGORITHM.md §6 for the byte and logical bit-count oracle: testdata/wire/probebits.bin and probebits.bits, plus exact.bin, trailing.bin and padding.bin under testdata/wire/packet-end/. Use the slot-specific vectors below to prove this feature.

THE TASK
Generate unsigned scalar and bits fields together for ProbeBits. Check its 9-, 33-, 64-, 32- and 64-bit values, all 202 logical bits and canonical bytes.
Shared inputs: examples/Wire.schema testdata/wire/probebits.bin testdata/wire/probebits.bits.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Truncate at the last field and require refusal.
NegativeControl: Reverse the two 32-bit words of the wide field and detect the wrong decoded value.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC TRANSPORT).
- Read `test/conformance/scala/TRIAL.md` and `test/conformance/scala/trial-driver`.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_scala`), runs `schema generate --lang scala --out emitted unit` on a generated `package trial` unit containing `type ProbeBits { small bits(9); boundary bits(33); wide bits(64); sensor uint32 | min = 0, max = 4294967295; nonce uint64 | min = 0, max = 18446744073709551615 }`, compiles `emitted/*.scala` into `trial.jar`, and invokes `trial.P02IntBits` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"p02-int-bits","op":"decode"|"encode","params":...,"input":...}`), expecting one JSON line on stdout.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; consume the whole 202-bit (26-byte) packet including final zero-padding verification and emit `{"ok":true,"value":{"bits9":"<dec>","bits33":"<dec>","bits64":"<dec>","uint32":"<dec>","uint64":"<dec>"}}` (mapping `small, boundary, wide, sensor, nonce` in declaration order).
- On `encode`, `input` has those five decimal-string fields; emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":202}}`.
- Emit `{"ok":false,"reason":"wire"}` on truncated/trailing/nonzero-padded wire input and `{"ok":false,"reason":"range"}` on an encoder argument outside its declared width.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
