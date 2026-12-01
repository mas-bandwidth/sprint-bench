---
language: odin
feature: table by-value pointers
slot: t06-table-by-value-pointers
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-fbdfc92e-901b-44e3-b2d1-362a7da32807
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_t06-table-by-value-pointers.go, internal/codegen/odin/runtime/slot_t06-table-by-value-pointers.odin, internal/codegen/odin/slot_t06-table-by-value-pointers_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T06TableByValuePointers(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T06TableByValuePointers(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=t06-table-by-value-pointers surface=table wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (t06-table-by-value-pointers: table by value pointers).
- Spec: docs/SPEC-TABLES.md §3 pointers.
- References name id-table slots, never invented byte offsets.
- Dangling or wrong-kind references refuse; target decoded at its table position.
- At this BASE, `internal/codegen/odin/odin.go` defines `Generate`, which emits a skeleton and never calls `emitTableByValuePointers`. The shared generator is outside PATHS. This card covers the public native slot and a local emission helper exercised by the slot test. The referee compiles the runtime file directly.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_t06-table-by-value-pointers.go`: `emitTableByValuePointers(u *ir.Unit) error` — keep this hook’s declared signature. Put the IR-driven emission helper in this Go file and call the helper from the slot test.
  2. `internal/codegen/odin/runtime/slot_t06-table-by-value-pointers.odin`: the pre-wired entry point (`run_t06`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/odin/runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_t06-table-by-value-pointers_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): Use tables/pointers/Graph.schema and testdata/wire/tables/graph_shared.bin and graph_empty.bin. The directory contains node records; an out-of-range pointer index or an index resolving to a known wrong target must refuse.
  - Refusal cases:
  - reference past id table end
  - wrong-kind reference
  - NegativeControl (`TestSlot_Odin_T06TableByValuePointersNegativeControl`): Point a reference past the id table in temp copy; refused. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_t06-table-by-value-pointers.odin`, the referee compiles `main.odin` calling `run_t06 :: proc() -> Packet_Error` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"t06-table-by-value-pointers","op":"decode"|"encode","params":...,"input":...}`; `params`: `{"unit":"graphdemo","root":"Scene"}` from `tables/pointers/Graph.schema`), expecting one JSON response line on stdout and `.None` return.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (`SPEC-TABLES` §§2–4) and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` on decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding fields matching their §22.2 default/empty condition) and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, print `{"ok":false,"reason":"<class>"}` (`blob_shared`, `wire_damaged`) and return `.None`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
