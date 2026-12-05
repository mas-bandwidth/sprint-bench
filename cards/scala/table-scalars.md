---
language: scala
feature: table scalars
slot: t01-table-scalars
revision: 7
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-2e7f6469-3752-4fa1-9444-f3dd72ddb9cc
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 3f6f9c2b2ef02f2941e6a063995d95b54388a7dc63143621d9d62061f1b2130d
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_T01TableScalars.go, internal/codegen/scala/runtime/slot_T01TableScalars.scala, internal/codegen/scala/slot_T01TableScalars_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_T01TableScalars(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_T01TableScalars(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=t01-table-scalars surface=table wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitT01TableScalars with checked ir.Unit. Return uniquely named emitted sources and include nativeT01TableScalars when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§2,3,22. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Emit Form-1 scalar field bodies and default elision using IR kinds and values. Compare the encoded edge fields and default root with the manifest's oracle family.
The generator is also run against an independently compiled Pilot declaration with reordered fields, different signed and unsigned widths, and different defaults. Both declarations use the same package, root, field names and trial entry point. Derive field order, kind, width, limits and elided values from the checked declaration. The request carries the values to encode or the bytes to decode. It carries no schema description. In each trial, every stored field known to that declaration uses its exact declared wire kind. Added unknown fields exercise the framing rules below. Conversion or refusal of a changed stored kind for a known field is outside this slot.
Shared inputs: testdata/wire/tables/scalars_default.bin testdata/wire/tables/scalars_edges.bin.
In testdata/conformance/tables/MANIFEST.txt, the rows previous_form_scalars_default and previous_form_scalars_edges identify archived Form-1 SimState inputs. Use those files for field-level checks of scalar byte order and default elision. Use tables/t01pilot/Pilot.schema for a round trip of the complete Pilot root. On read, skip the complete value of a well-formed entry with an undeclared field ID using its wire kind, then continue reading subsequent entries (§4). Materialize defaults for absent declared fields. The first use of each trailer ID follows directory order, including inside a skipped field. Each distinct ID has one directory entry and every entry must be used. The same ID can occur in different table bodies, but a single body cannot repeat a field. The root's end marker immediately precedes the directory. Refuse wire_damaged on a violation (§3).
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Truncate a fixed-width scalar body within its declared extent.
NegativeControl: Reverse a multi-byte scalar's native byte order and detect the altered value.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/scala/TRIAL.md`, `test/conformance/scala/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_scala`), runs `schema generate --lang scala --out emitted unit` on the target Form-1 schema unit (`params`: `{"unit":"t01pilot","root":"Pilot"}` from `tables/t01pilot/Pilot.schema`), compiles `emitted/*.scala` into `trial.jar`, and invokes `trial.T01TableScalars` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The Scala generator checks completion using that same pointer as its key.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared scalar defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, emit `{"ok":false,"reason":"<class>"}`. For these two integer schemas, use the following transport names. On encode, a correctly typed, storage-representable integer outside the field's declared inclusive bounds is a rejected writer argument (`invalid_value`, SPEC-TABLES §22.2). On decode, a structurally valid frame carrying such a value at its declared kind refuses `out_of_range` (§4). A truncated body or damaged directory refuses `wire_damaged`. Accept both inclusive bounds. This trial supplies canonical JSON of the correct scalar types and tests one refusal condition at a time.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
