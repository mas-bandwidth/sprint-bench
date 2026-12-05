---
language: kotlin
feature: table blobs
slot: t05-table-blobs
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-1d7599cb-e429-4d84-9895-155a9c9db866
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 4
cases_sha256: 6802915405f737fbde70c01fc175984ffed625f6b146c1cc92af49b17a6c267a
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_t05-table-blobs.go, internal/codegen/kotlin/runtime/slot_t05-table-blobs.kt, internal/codegen/kotlin/slot_t05-table-blobs_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T05TableBlobs(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T05TableBlobs(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=t05-table-blobs surface=table wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY

Use the three Kotlin slot paths at the pinned BASE. The tagged compiler calls emitT05TableBlobs with a checked ir.Unit. Emit the Kotlin implementation from that hook, include nativeT05TableBlobs if used, and append the original *ir.Struct pointer from ir.File.Tables to feature.Output.Complete for each table this slot handles. Generate reads those same pointers. The foundation runtime, JDK, and compiler are supplied by BASE and the pinned toolchain.

THE TASK

Implement Form-1 blob lookup and canonical writing for the Asset and Catalog declarations in tables/blobs/Assets.schema. The compiler also receives a declaration of the same two tables with Catalog.thumb renamed to preview. All other fields and their kinds stay the same. Read the checked field names, wire IDs, kinds, targets, and declaration order from the compiled unit. Both compiled artifacts receive the same public root and unit names.

Read docs/SPEC-TABLES.md §§2.5, 3–4, 16 and 22 for the directory, node indices, id trailer, JSON values and canonical write order. Inputs cover a Catalog and its optional acyclic Asset chain. A scalar name is a bounded string; kind is a uint32; blob fields are nullable pointers to bytes or string. Values respect declared scalar bounds. Each table node in this task has at most one incoming pointer. A null blob, a present string or byte blob of length zero, and two distinct blobs with equal contents are all distinct cases. Allocate a new blob node for each present pointer when writing; resolve reads by node index, not by the payload bytes. Decode returns the declared default for an absent field.

On read, an explicit pointer index of zero means null for both table and blob targets. It consumes no directory node. For Asset.kind, accept unsigned 8-bit and 16-bit stored integers by zero-extension to the declared uint32. Accept the declared uint32 unchanged. A signed integer of any width or a wider unsigned integer is incompatible, including when the value would fit. These read-side evolution rules do not change the canonical writer's declared type.

The reader also encounters an undeclared uint32 or inline string field, or a known string field stored with a different integer or byte-array kind. Skip an undeclared uint32 at its four-byte wire width and an undeclared string at its framed byte length, validating UTF-8. Determine the framing from the stored kind before comparing it with a known field. An undefined kind, a truncated stored integer or invalid UTF-8 returns wire_damaged, including at a named field. A well-framed incompatible known field returns kind_mismatch. For a single repeated pointer to one blob node, return blob_shared. A dangling directory reference or a blob node with the wrong target type returns wire_damaged. Inputs include valid Form-1 frames and these single-fault families. The task does not require support for other table forms, shared table objects, unrelated field families or a general compatibility checker.

PUBLIC WITNESSES

The manifest at testdata/conformance/tables/MANIFEST.txt identifies the fixtures testdata/wire/tables/blob_empty.bin, blob_shared.bin and blob_equal_bytes.bin. Replace both failing Go witnesses. Invoke runSlotNative with actual generated sources, including the foundation runtime, and a Kotlin suite named sprint.SlotSuite. Check decoded values, canonical re-encoding and the two distinct equal-content nodes. Include a negative control that would detect a codec coalescing equal blob bytes. Independently assert a refused shared or dangling reference. Run Kotlin 2.4.21 and kotlin-test with JUnit Console on JDK 21. Do not use fixture lookups as an implementation.

TRIAL DRIVER CONTRACT

Read test/conformance/kotlin/TRIAL.md and test/conformance/kotlin/trial-driver. The grader builds ./cmd/schema with the schema_leg_kotlin tag, generates Kotlin sources from each checked schema separately, and compiles each set of sources into a separate jar. Each jar receives one UTF-8 JSON line on stdin via trial.T05TableBlobs and prints one complete UTF-8 JSON reply.

- params is {"unit":"blobdemo","root":"Catalog"} for both compiled declarations.
- For decode, input is {"bytes":"<lowercase hex>"}. Return {"ok":true,"value":<canonical JSON record>}. Encode byte blobs as base64; return null for absent pointers.
- For encode, input is the canonical JSON record. Return {"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}.
- For refusal, return {"ok":false,"reason":"<class>"} using the single-fault classes above.

REPORT

List the three owned paths, both public test outcomes and which behavior the negative control distinguishes.
