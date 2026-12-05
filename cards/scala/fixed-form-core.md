---
language: scala
feature: fixed form core
slot: f01-fixed-form-core
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-f96efd9c-408c-49fd-ac3e-acdfd05e1fad
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 2
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_F01FixedFormCore.go, internal/codegen/scala/runtime/slot_F01FixedFormCore.scala, internal/codegen/scala/slot_F01FixedFormCore_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_F01FixedFormCore(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_F01FixedFormCore(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=f01-fixed-form-core surface=fixed wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitF01FixedFormCore with checked ir.Unit. Return uniquely named emitted sources and include nativeF01FixedFormCore when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §3.4; FIXED-FORM-ALGORITHM §§1–4. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional. Implement Form 3 from docs/FIXED-FORM-ALGORITHM.md. Prove against committed bytes: this tree has no `make tables-fixedform-corpus` target (FIXED-FORM-ALGORITHM §7), so use the form-3 files that testdata/conformance/tables/MANIFEST.txt lists for unit tblfixedevo (test/tables/fixedevo): fixedevo_v3_min.bin and fixedevo_v3_full.bin read clean under the current layout, sp_fixed_reserved_byte_1.bin is refused.

THE TASK
Emit current-layout fixed header validation and record framing using IR-provided layout bytes/hash and record width. Expose framing with explicit expected writer layout identity and record width so f02 can call it with a known historical layout. Exercise it here with only the current layout. Read and reframe the golden record; decode a scalar with the computed offset in a simple auxiliary root.
Shared inputs: test/tables/fixedevo testdata/conformance/tables/wire/fixedevo_v3_min.bin testdata/conformance/tables/wire/sp_fixed_reserved_byte_1.bin.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Refuse the shared nonzero reserved-byte case.
NegativeControl: Flip a single bit of the expected layout hash, leaving the payload and width untouched, and detect the mismatch.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FIXED-FORM TRANSPORT).
- Read `test/conformance/scala/TRIAL.md`, `test/conformance/scala/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, `docs/SPEC-TABLES.md` §§16, 18, and `test/tables/V1.schema`.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_scala`), runs `schema generate --lang scala --out emitted unit` on the public fixed-table schema unit (`params: {"unit":"tblv1","root":"Cfg"}` from `test/tables/V1.schema`), compiles `emitted/*.scala` (plus any `emitted/*.java`) into `trial.jar`, and invokes `trial.F01FixedFormCore` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f01-fixed-form-core","op":"decode"|"encode","params":{"unit":"tblv1","root":"Cfg"},"input":...}`), expecting one JSON response line on stdout. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The generator checks completion using that same pointer.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-3 fixed-form header (`0x03` form byte, reserved zero bytes, 8-byte layout digest matching current `Cfg`), exact record width, and field/enum/union/UTF-8/bounds invariants (`docs/FIXED-FORM-ALGORITHM.md`, `SPEC-TABLES` §18), and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` on decode; omit unset `?T` optionals per §16; enum names as strings; enum-keyed `[Slot]...` arrays as `{"Alpha":...,"Beta":...,"Gamma":...,"Delta":...}`; union as `{"<arm>":<arm value>}`).
- On `encode`, `input` is that `SPEC-TABLES` §16 canonical JSON object; write canonical Form-3 fixed-form bytes and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, emit `{"ok":false,"reason":"<class>"}` with the first applicable refusal class from `docs/FIXED-FORM-ALGORITHM.md` §4. In particular, a complete header with a nonzero reserved byte refuses as `reserved_not_zero`; a short header refuses as `truncated`, and an unknown layout hash as `layout_unknown`.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
