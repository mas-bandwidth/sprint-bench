---
language: scala
feature: strings and bytes
slot: p06-strings-bytes
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-e4a49720-b1d4-40eb-a9fe-c242d6e17dd8
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_P06StringsBytes.go, internal/codegen/scala/runtime/slot_P06StringsBytes.scala, internal/codegen/scala/slot_P06StringsBytes_test.go
NEEDS: none
TEST: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P06StringsBytes(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P06StringsBytes(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=p06-strings-bytes surface=packet wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitP06StringsBytes with checked ir.Unit. Return uniquely named emitted sources and include nativeP06StringsBytes when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC §§4.3,5; PACKET-WIRE-ALGORITHM §§1.2,1.3,3.6. Use the packet fixtures named below. The packet-end README describes a separate three-bit schema for the exact-length and terminal-padding checks. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional. Implement packet fields as the LSB-first bit stream in docs/SPEC.md §4.3 and docs/PACKET-WIRE-ALGORITHM.md. Use docs/PACKET-WIRE-ALGORITHM.md §6 for the byte and logical bit-count oracle: testdata/wire/probebits.bin and probebits.bits, plus exact.bin, trailing.bin and padding.bin under testdata/wire/packet-end/. Use the slot-specific vectors below to prove this feature.

THE TASK
Emit bounded length, alignment and payload handling for string and bytes. Execute the write-text matrix and compare a valid native field with the shared packet bytes; distinguish opaque bytes from UTF-8.
Shared inputs: test/packet-write-text/Text.schema test/packet-write-text/cases.txt testdata/wire/chat.bin testdata/wire/chat.bits.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Reject an interior NUL or invalid UTF-8 string and an over-capacity length.
NegativeControl: Substitute an opaque-byte read for a string read and show a malformed string is wrongly accepted.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC TRANSPORT).
- Read `test/conformance/scala/TRIAL.md` and `test/conformance/scala/trial-driver`.
- The trial harness runs `schema generate --lang scala --out emitted unit` on `package trial` declaring `type String<N> { payload string(<N>) }` and `type Bytes<N> { payload bytes(<N>) }` (e.g. `String8`, `Bytes8`), compiles `emitted/*.scala`, and invokes `trial.P06StringsBytes` with one JSON request line on stdin (`params: {"layout":"string"|"bytes","max":"<N>"}`).
- On `encode`, `input` is `{"bytes":"<payload lowercase hex>"}`; output `{"ok":true,"value":{"bytes":"<packet lowercase hex>","bits":<logical bit count>}}`.
- On `decode`, `input` is `{"bytes":"<packet lowercase hex>"}`; output `{"ok":true,"value":{"bytes":"<payload lowercase hex>","bits":<logical bit count>}}` plus `"text":"<decoded UTF-8>"` when `layout == "string"` (keep zero and non-UTF-8 octets when `layout == "bytes"`).
- Report `{"ok":false,"reason":"<reason>"}` with `length_out_of_range` for length > max, `interior_null` for NUL inside `string`, `invalid_utf8` for ill-formed UTF-8 inside `string`, and `wire` for truncated/trailing/nonzero-padded packets.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
