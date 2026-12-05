---
language: scala
feature: floats and compressed floats
slot: p04-floats-compressed
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: dc4603cf3240fcb08bc2a187d3e862521c797defb841f6a181ee534dedf846b8
canary: sprint-cards-813043f3-90d3-4f94-9ee1-57ae051c14d7
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_P04FloatsCompressed.go, internal/codegen/scala/runtime/slot_P04FloatsCompressed.scala, internal/codegen/scala/slot_P04FloatsCompressed_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=p04-floats-compressed surface=packet wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitP04FloatsCompressed with checked ir.Unit. Return uniquely named emitted sources and include nativeP04FloatsCompressed when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC §4.3; PACKET-WIRE-ALGORITHM §§2.5,3.4. Use the packet fixtures named below. test/packet-end/PacketEnd.schema declares the separate three-bit schema behind the exact-length and terminal-padding checks. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional. Implement packet fields as the LSB-first bit stream in docs/SPEC.md §4.3 and docs/PACKET-WIRE-ALGORITHM.md. Use docs/PACKET-WIRE-ALGORITHM.md §6 for the byte and logical bit-count oracle: testdata/wire/probebits.bin and probebits.bits, plus exact.bin, trailing.bin and padding.bin under testdata/wire/packet-end/. Use the slot-specific vectors below to prove this feature.

THE TASK
Emit binary32 compressed scalars using the checked IR bounds and ir.CompressedFloatParams for wire steps and width. Field.Steps is the binary64 projection used for compatibility. Verify both exact endpoint encodings and decode/encode stability for an interior step.
Shared inputs: test/packet-cfloat-endpoints/PacketRatio.schema test/packet-cfloat-endpoints/ratio-endpoints.txt test/packet-write-cfloat/cases.txt.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Apply the shared writer matrix to NaN and out-of-range values. The Scala writer refuses each of them in every build, before quantizing.
NegativeControl: Shift the maximum endpoint by one quantum and detect the incorrect packet byte.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC TRANSPORT).
- Read `test/conformance/scala/TRIAL.md` and `test/conformance/scala/trial-driver`.
- The trial harness runs `schema generate --lang scala --out emitted unit` on `package trial` declaring `type Float32 { value float32 }`, `type Float64 { value float64 }`, `type Compressed { value float32 | min = 0, max = 10, resolution = 0.1 }`, `type Offset { value float32 | min = -0.5, max = 6.4, resolution = 0.3 }`, and `type Span { value float32 | min = -3, max = 12.6, resolution = 0.02 }`, compiles `emitted/*.scala`, and invokes `trial.P04FloatsCompressed` with one JSON line on stdin.
- `params` is `{"layout":"float32"}`, `{"layout":"float64"}`, or `{"layout":"compressed_float","min":"<min>","max":"<max>","resolution":"<resolution>"}` carrying the declared triple of `Compressed` (`"0"`, `"10"`, `"0.1"`), of `Offset` (`"-0.5"`, `"6.4"`, `"0.3"`) or of `Span` (`"-3"`, `"12.6"`, `"0.02"`); the triple selects the emitted type.
- For `float32` / `float64`: `decode` takes `input: {"bytes":"<lowercase wire hex>"}` and outputs `{"ok":true,"value":{"bits":"<lowercase 8- or 16-hex IEEE-754 raw bits>"}}` (preserving `-0.0` and subnormals); `encode` takes `input: {"bits":"<lowercase 8- or 16-hex IEEE-754 raw bits>"}` and outputs `{"ok":true,"value":{"bytes":"<lowercase wire hex>","bits":32|64}}`. NaN or Infinity on either `decode` or `encode` returns `{"ok":false,"reason":"non_finite_float"}`; a truncated packet or a trailing byte returns `{"ok":false,"reason":"wire"}`.
- For `compressed_float` the value travels as a real binary32 number, and the step count and bit width are the float32 ones of the selected declaration (`ir.CompressedFloatParams`). `encode` takes `input: {"float":"<lowercase 8-hex IEEE-754 binary32 raw bits>"}`, quantizes that value by PACKET-WIRE-ALGORITHM §2.5, and outputs `{"ok":true,"value":{"bytes":"<lowercase wire hex>","bits":<bit width>}}`. On `encode`, NaN or Infinity returns `{"ok":false,"reason":"non_finite_float"}` and a finite value below `min` or above `max` (compared as binary32) returns `{"ok":false,"reason":"out_of_range"}`; `-0.0` is in range wherever `0.0` is. `decode` takes `input: {"bytes":"<lowercase wire hex>"}` and outputs `{"ok":true,"value":{"integer":"<decimal step index>","float":"<lowercase 8-hex raw bits of the binary32 value §3.4 reconstructs>","bits":<bit width>}}`. On `decode`, a step index above the step count returns `{"ok":false,"reason":"compressed_above_steps"}`; an empty or truncated packet, a trailing byte, or a nonzero padding bit returns `{"ok":false,"reason":"wire"}`.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
