---
language: odin
feature: table blobs
slot: t05-table-blobs
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-c6ca98d0-5bf6-433b-bed7-c4a62651c8a2
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 4
cases_sha256: dd8846df7dbf8b3544808d95c51203cdd8d4897e64d596f8840722aac615dc13
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_t05-table-blobs.go, internal/codegen/odin/runtime/slot_t05-table-blobs.odin, internal/codegen/odin/slot_t05-table-blobs_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T05TableBlobs(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T05TableBlobs(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=t05-table-blobs surface=table wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use `Packet_Error` from `runtime/packet.odin`. The trial entry point returns `.None` after writing a completed success or named wire refusal. Run offline, avoid panics and isolate test files with `t.TempDir()` and `t.Parallel()`.

THE TASK (t05-table-blobs: table blobs).
- Spec: docs/SPEC-TABLES.md §3 blobs.
- Blob = counted byte content under the table blob encoding (not the packet BYTES primitive).
- If a blob’s encoded length exceeds the enclosing record, refuse before reading its payload.
- At this BASE the shared `Generate` in `internal/codegen/odin/odin.go` emits a skeleton. The three owned files provide the native wire implementation and a separately callable generator helper. The referee builds the native runtime and compiles and runs the Odin source your helper emits.
- Hooks to fill in:
  1. In `internal/codegen/odin/slot_t05-table-blobs.go`, keep `emitTableBlobs(u *ir.Unit) error` and add `tableBlobMembersSource(u *ir.Unit) (string, error)`. The hook and helper reject a nil unit and succeed on a checked unit. The helper returns a self-contained UTF-8 Odin file in package `blob_members` with `blob_member_count :: proc() -> int` and `blob_member :: proc(i: int) -> string`. For indices 0 through count minus one, return the unit’s qualified blob-pointer member names in lexical order. BASE’s `ir.BlobPointerFields(u)` defines the names, including `*bytes` and `*string` members, and excludes ordinary table pointers. The result depends on the checked declaration. Exercise your helper in the slot test.
  2. `internal/codegen/odin/runtime/slot_t05-table-blobs.odin`: the pre-wired entry point (`run_t05`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/odin/runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_t05-table-blobs_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): Use tables/blobs/Assets.schema and the blob_empty, blob_equal_bytes, and blob_shared rows in testdata/conformance/tables/MANIFEST.txt. Separate equal-content nodes are legal. A shared blob index refuses as blob_shared. A blob length beyond the enclosing record refuses as wire_damaged.
  - Refusal cases:
  - length above bound
  - truncated payload
  - NegativeControl (`TestSlot_Odin_T05TableBlobsNegativeControl`): Truncate blob payload one byte in temp copy; refused. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_t05-table-blobs.odin`, the referee compiles `main.odin` calling `run_t05 :: proc() -> Packet_Error` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"t05-table-blobs","op":"decode"|"encode","params":...,"input":...}`; `params`: `{"unit":"blobdemo","root":"Catalog"}` from `tables/blobs/Assets.schema`), expecting one JSON response line on stdout and `.None` return.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (`SPEC-TABLES` §§2–4) and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` on decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding fields matching their §22.2 default/empty condition) and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- Decode the fixed Catalog reader schema. For this slot, writer evolution is limited to added fields of type `bool`, `uint8`, `uint32` or UTF-8 `string`. Skip each such unknown field by its stored kind and width, then continue reading the known fields. Validate the skipped bytes: Boolean accepts only zero or one, and string payloads use the BASE text rules. Truncated values, malformed Boolean bytes and invalid text refuse as `wire_damaged`. Other writer extensions are outside this slot. Unsigned 8- and 16-bit representations of the known `Asset.kind` widen to its declared uint32. Every entry in the ID trailer must be referenced, in first-use order across the complete wire. Refuse unused or out-of-order entries as `wire_damaged`. A known field stored with a valid incompatible kind is `kind_mismatch`. An out-of-bounds blob index or a blob pointer to a node of the wrong type is `wire_damaged`; two slots designating the same blob node refuse as `blob_shared`. Equal byte content in distinct nodes and present empty blobs remain valid.
- On refusal, print `{"ok":false,"reason":"<class>"}` and return `.None`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
