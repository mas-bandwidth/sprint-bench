---
language: odin
feature: table blobs
slot: t05-table-blobs
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-c6ca98d0-5bf6-433b-bed7-c4a62651c8a2
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 2
cases_sha256: 01119f6a34b86f079874ad10d144433eba11ed1fa35eb858da87f4f4abfd9cc7
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_t05-table-blobs.go, internal/codegen/odin/runtime/slot_t05-table-blobs.odin, internal/codegen/odin/slot_t05-table-blobs_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T05TableBlobs(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T05TableBlobs(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=t05-table-blobs surface=table wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (t05-table-blobs: table blobs).
- Spec: docs/SPEC-TABLES.md §3 blobs.
- Blob = counted byte content under the table blob encoding (not the packet BYTES primitive).
- Length above bound refuses before payload.
- At this BASE, `internal/codegen/odin/odin.go` defines `Generate`, which emits a skeleton and never calls `emitTableBlobs`. The shared generator is outside PATHS. This card covers the public native slot and a local emission helper exercised by the slot test. The referee compiles the runtime file directly.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_t05-table-blobs.go`: `emitTableBlobs(u *ir.Unit) error` — keep this hook’s declared signature. Put the IR-driven emission helper in this Go file and call the helper from the slot test.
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
- On refusal, print `{"ok":false,"reason":"<class>"}` (`blob_shared`, `wire_damaged`) and return `.None`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
