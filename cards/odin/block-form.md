---
language: odin
feature: block form
slot: f03-block-form
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-262735ce-0517-4ba3-a692-d79d43ca71f0
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_f03-block-form.go, internal/codegen/odin/runtime/slot_f03-block-form.odin, internal/codegen/odin/slot_f03-block-form_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F03BlockForm(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F03BlockForm(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=f03-block-form surface=fixed wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (f03-block-form: block form).
- Spec: docs/SPEC-TABLES.md §19 (block form).
- At BASE, Generate emits the foundation skeleton and the slot hook returns only error. Exercise an IR-driven helper from the slot test when checking generated code. The trial compiles the slot runtime directly.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_f03-block-form.go`: `emitBlockForm(u *ir.Unit) error` — emit this construct for the generated Odin surface.
  2. `internal/codegen/odin/runtime/slot_f03-block-form.odin`: the pre-wired `run` entry — implement the runtime surface for this construct over the foundation packet runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_f03-block-form_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): Decode testdata/wire/tables/block_padded.bin with the projection from tables/block/Padded.schema and Render.schema. Match testdata/conformance/tables/block/block_padded.dump including its trailing newline.
  - Refusal cases: truncated wire, out-of-range counts/lengths/offsets, and this construct's named refusals.
  - NegativeControl (`TestSlot_Odin_F03BlockFormNegativeControl`): Use a packed row stride instead of the declared stride in a disposable copy and detect the changed row-1 tag or ID.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_f03-block-form.odin`, the referee compiles `main.odin` calling `run_f03 :: proc() -> Packet_Error` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f03-block-form","op":"decode","params":{"unit":"blockdemo","root":"PaddedFrame"},"input":{"bytes":"<lowercase hex>"}}` against `tables/block/Padded.schema`), expecting one JSON line on stdout and `.None` return.
- Validate the Form-4 block header, layout digest, projection/row bounds, stride, UTF-8/no-NUL strings, and finite floats (`SPEC-TABLES` §§19.1–19.4). On valid input, print `{"ok":true,"value":{"dump":"<canonical block dump ending with \n>"}}` matching `testdata/conformance/tables/block/block_padded.dump`. On any header/digest/extent/field violation, print `{"ok":false,"reason":"bad_layout"}` and return `.None`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
