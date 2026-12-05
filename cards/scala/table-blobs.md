---
language: scala
feature: table blobs
slot: t05-table-blobs
base: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-0fc14b8e-2335-41d3-a661-8585061fd271
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 7
cases_sha256: b3242a8c8911ad7809378c45ff56d197cb64e414978750142796c37cabd6c6c8
---
tier: pro
BASE: eede23fd6889a84c10b2a2fc985c6979ebaa1f25
PATHS: internal/codegen/scala/slot_T05TableBlobs.go, internal/codegen/scala/runtime/slot_T05TableBlobs.scala, internal/codegen/scala/slot_T05TableBlobs_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_T05TableBlobs(|NegativeControl)$" ./internal/codegen/scala/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_scala -v -count=1 -run "^TestSlot_Scala_T05TableBlobs(|NegativeControl)$" ./internal/codegen/scala/
TAGS: lang=scala slot=t05-table-blobs surface=table wave=1 base_sha=eede23fd6889a84c10b2a2fc985c6979ebaa1f25

THE REPOSITORY
mas-bandwidth/schema, at exact commit eede23fd6889a84c10b2a2fc985c6979ebaa1f25 (trial-clean/scala). The tagged compiler already calls emitT05TableBlobs with checked ir.Unit. Return uniquely named emitted sources and include nativeT05TableBlobs when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Read docs/PACKET-WIRE-ALGORITHM.md and docs/FIXED-FORM-ALGORITHM.md. This card follows SPEC-TABLES §§2.5,3.1. For wire cases, testdata/conformance/tables/MANIFEST.txt maps case IDs to schemas. Keep compiler-computed layout and digest values from IR. Follow docs/SPEC-CONFORMANCE.md and docs/SPEC-TESTS.md, including docs/SPEC-TESTS-UNIT.md, docs/SPEC-TESTS-FUNCTIONAL.md and docs/SPEC-TESTS-NIGHTLY.md. This native gate is functional.

THE TASK
Generate blob-node lookup by wire reference, preserving null and present-empty nodes. Follow the manifest verdicts: two distinct nodes with equal bytes are accepted and preserve separate identity; two wire references sharing one blob node are refused.
Shared inputs: testdata/wire/tables/blob_empty.bin testdata/wire/tables/blob_shared.bin testdata/wire/tables/blob_equal_bytes.bin.
Positive: compare native decoded field values and canonical re-encoding with the independent oracle. For text, dumps, or descriptors compare the corresponding canonical output.
Refusal: Reject an out-of-range blob reference and the wire-refused blob_shared fixture.
NegativeControl: Deduplicate by byte content and detect the lost identity in the equal-bytes fixture.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Scala 3.10.1, scala-cli test --server=false and MUnit on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/scala/TRIAL.md`, `test/conformance/scala/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_scala`), runs `schema generate --lang scala --out emitted unit` on the target Form-1 schema unit (`params`: `{"unit":"blobdemo","root":"Catalog"}` from `tables/blobs/Assets.schema`), compiles `emitted/*.scala` into `trial.jar`, and invokes `trial.T05TableBlobs` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The generator checks completion using that same pointer.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; the acyclic `Catalog.head` / `Asset.next` chain has no second incoming path to an Asset; materialize declared scalar defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On decode, pointer index 0 denotes null even when an older writer explicitly stored the pointer field. This applies to both blob and table pointers. The canonical encoding of a null field still elides it (§3.1).
- On refusal, emit `{"ok":false,"reason":"<class>"}` using SPEC-TABLES §4. When an older writer stores Asset.kind as uint8 or uint16, widen that unsigned value to the declared uint32. A signed kind is incompatible even when its number fits. A present known field stored with a valid incompatible wire kind refuses `kind_mismatch`. Skip a well-formed undeclared scalar according to its stored wire kind, including a Boolean, a fixed-width numeric field, an enum identity and text. For every field, type and enum-value reference, first use introduces the next trailer ID in order, starting at 1. Every ID in the trailer must be used. Broken reference order or an unused trailer ID refuses `wire_damaged` (§3). Structurally damaged wire (including a truncated undeclared scalar or invalid UTF-8 in an undeclared text field) refuses `wire_damaged`. A blob pointer to the wrong node type or outside the directory is `wire_damaged`; two pointer slots naming the same blob refuse `blob_shared`.
- Generate for the checked declaration. The same Catalog and Asset unit can rename the Catalog thumbnail bytes-pointer field. Derive its JSON key and wire ID from that field in the checked unit. The package, root, other field types and order, JVM entry point, and request label stay the same.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
