---
language: scala
feature: table strings and bytes
slot: t04-table-strings-bytes
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-29f71776-83b5-45f7-866e-6a303d8ca408
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 2
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_T04TableStringsBytes.go, internal/codegen/scala/runtime/slot_T04TableStringsBytes.scala, internal/codegen/scala/slot_T04TableStringsBytes_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=t04-table-strings-bytes surface=table wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitT04TableStringsBytes with checked ir.Unit. Return uniquely named emitted sources and include nativeT04TableStringsBytes when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§2,3,16.2. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Emit bounded inline text and opaque-byte payloads including their lengths. Preserve a valid escaped-text value and byte-exact opaque data.
Shared inputs: testdata/wire/skipped-value/MANIFEST.tsv testdata/wire/skipped-value/string-illformed.bin testdata/wire/tables/text_escapes.bin.
The table manifest labels text_escapes.bin previous_form for the complete ProfileConfig. Exercise its escaped-text field independently. Use the length-delimited text payloads from skipped-value for field checks and Note.schema for a complete Form-1 round trip, including seq and its default of 7.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Hold the shared ill-formed UTF-8 and embedded-zero cases to the manifest verdicts.
NegativeControl: Disable UTF-8 validation for a malformed input and detect the changed verdict.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/scala/TRIAL.md`, `test/conformance/scala/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_scala`), runs `schema generate --lang scala --out emitted unit` on the target Form-1 schema unit (`params`: `{"unit":"t04pilot","root":"Note"}` from `tables/t04pilot/Note.schema`), compiles `emitted/*.scala` into `trial.jar`, and invokes `trial.T04TableStringsBytes` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The generator checks completion using that same pointer.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared scalar defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, emit `{"ok":false,"reason":"<class>"}` using SPEC-TABLES §4 refusal classes (`wire_damaged`). A malformed UTF-8 sequence or interior NUL in a used string byte is wire_damaged at this table boundary. Keep the field-level diagnostics for the skipped-value tests.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
