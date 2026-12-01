---
language: scala
feature: ranged integers
slot: p03-ranged-int
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-aa5c0c8e-f18b-4764-8271-b664dbd82fa5
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_P03RangedInt.go, internal/codegen/scala/runtime/slot_P03RangedInt.scala, internal/codegen/scala/slot_P03RangedInt_test.go
NEEDS: none
TEST: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P03RangedInt(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=/opt/nova/sdk/jdk-21.0.12.1_1 go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_P03RangedInt(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=p03-ranged-int surface=packet wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitP03RangedInt with checked ir.Unit. Return uniquely named emitted sources; `Generate` always adds `SchemaWireRuntime.scala` (package `schema.scalaport`: `BitReader`, `BitWriter`, `WireRefusal`) itself. The base `internal/codegen/scala/runtime/slot_P03RangedInt.scala` (embedded as `nativeP03RangedInt`) is only a stub `trial.P03RangedInt` object: the trial bridge defines its own `trial.P03RangedInt`, so never emit that stub. Replace the file with whatever runtime helper your emitted objects call (for example in package `schema.scalaport`), or emit nothing from it. Claim Complete only for a fully implemented declaration. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md. This card follows SPEC §§4.3,4.6; PACKET-WIRE-ALGORITHM §§2.1,3.2. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional. Implement packet fields as the LSB-first bit stream in docs/SPEC.md §4.3 and docs/PACKET-WIRE-ALGORITHM.md: bits_required = 0 when min == max, else bitlen(max - min) computed in the unsigned 64-bit domain; the wire holds offset = unsigned(value) - unsigned(min), LSB-first; a read refuses an offset above unsigned(max) - unsigned(min) and never clamps. Use docs/PACKET-WIRE-ALGORITHM.md §6 for the byte and logical bit-count oracle: exact.bin, trailing.bin and padding.bin under testdata/wire/packet-end/ with their .bits files. Use the slot-specific vectors below to prove this feature.

THE TASK
Generate bounded integer offset encoding: for every packet declaration whose one field is a ranged integer with bounds that fit a signed 64-bit Long, emit an object in the unit's package with the declaration's name and the two methods `def read(reader: BitReader): Long` and `def write(writer: BitWriter, value: Long): Unit` (`BitReader`/`BitWriter` from `schema.scalaport`), and claim that declaration in `feature.Output.Complete`. End.value=3 takes three logical bits; verify against the pin. Include a shifted signed interval, a range crossing zero whose span is above 2^31, the full signed 64-bit range, and a singleton that consumes zero bits.
Defaults: a field with no `= <default>` starts at 0, so the checker refuses a ranged field whose range excludes 0 unless it declares an in-range default. Declare one whenever min > 0 or max < 0, using the in-range value nearest 0 (as the trial's p03-unit.py does), e.g. `value int16 = -1 | min = -300, max = -1` or `value int32 = 7 | min = 7, max = 7`.
Build checked units in the test with `parser.Parse` (internal/parser) and `check.Unit` (internal/check), then call Generate: importing ./compiler from this package's test is an import cycle under the tag. Use test/packet-end/PacketEnd.schema from the repo plus a small ranged-only schema the test writes to t.TempDir().
Shared inputs: test/packet-end/PacketEnd.schema testdata/wire/packet-end/exact.bin testdata/wire/packet-end/exact.bits testdata/wire/packet-end/padding.bin testdata/wire/packet-end/trailing.bin.
Positive: decode exact.bin through the generated End object (value 3, cursor at the .bits count, packet end accepted) and re-encode it byte-identically; round-trip the other ranges against expected bytes computed in Go independently of the generated code.
Refusal: Reject raw offsets 6 and 7 for the interval 0..5 (WireRefusal on read), reject nonzero tail padding and the trailing byte at the packet-end check, reject a truncated read, and reject out-of-range writes with IllegalArgumentException.
NegativeControl: In a t.TempDir() copy of exact.bin (the single byte 0x03), change the offset to 6 with clean padding (byte 0x06) and prove that the generated read throws WireRefusal from the range check.
Replace both failing witnesses in `internal/codegen/scala/slot_P03RangedInt_test.go`. Call runSlotNative with emitted sources (Generate's output, which includes the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- Read `test/conformance/scala/TRIAL.md`, `test/conformance/scala/p03-unit.py`, `test/conformance/scala/p03-bridge.scala.in` and `test/conformance/scala/trial-driver`.
- For each observation the trial harness runs `p03-unit.py` on one bound pair, which writes `unit/Trial.schema` (`package trial`, one declaration `type R<min>_<max> { value int64 = <default> | min = <min>, max = <max> }`, where a minus sign in the name is spelled `m`, e.g. `R0_5` or `Rm100_100`, and `<default>` is the in-range value nearest 0) and `Bridge.scala` (`package trial; object P03RangedInt`). It runs the tagged `schema generate --lang scala --out emitted unit` and compiles `emitted/*.scala` together with `Bridge.scala` and nothing else, so the emitted sources must carry every helper your objects call. Bounds range over the whole signed 64-bit domain, including singletons.
- Because `Bridge.scala` defines `trial.P03RangedInt`, emit no `trial.P03RangedInt`. `emitP03RangedInt` must emit the declaration's object in `package trial` with `def read(reader: BitReader): Long` and `def write(writer: BitWriter, value: Long): Unit` and mark it in `feature.Output.Complete`.
- Each method processes the field at the current bit cursor without consuming packet-end (`Bridge.scala` reads `reader.position` and calls `reader.finish()`). Decode an unused offset (`offset > unsigned(max) - unsigned(min)`) by throwing `WireRefusal` (`schema.scalaport.WireRefusal`); reject out-of-range `write` input with `IllegalArgumentException`; a singleton (`min == max`) consumes 0 bits.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal cases, and discrepancy detected by NegativeControl.
