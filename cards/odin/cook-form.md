---
language: odin
feature: cook form
slot: f04-cook-form
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-2a3ccf31-e796-4794-b4f4-a49e729c4dae
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_f04-cook-form.go, internal/codegen/odin/runtime/slot_f04-cook-form.odin, internal/codegen/odin/slot_f04-cook-form_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F04CookForm(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F04CookForm(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=f04-cook-form surface=fixed wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (f04-cook-form: cook form).
- Spec: docs/SPEC-TABLES.md §7 (cook form).
- At BASE, Generate emits the foundation skeleton and the slot hook returns only error. Exercise an IR-driven helper from the slot test when checking generated code. The trial compiles the slot runtime directly.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_f04-cook-form.go`: `emitCookForm(u *ir.Unit) error` — emit this construct for the generated Odin surface.
  2. `internal/codegen/odin/runtime/slot_f04-cook-form.odin`: the pre-wired `run` entry — implement the runtime surface for this construct over the foundation packet runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_f04-cook-form_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): Use the root_default and root_full rows from testdata/conformance/tables/MANIFEST.txt, their json/<case>.json values, and cook-write/<case>.cook and <case>-be.cook. These pairs carry the full tables/examples unit build identity. Check canonical LE cook bytes and foreign-order refusal.
  - Refusal cases: truncated wire, out-of-range counts/lengths/offsets, and this construct's named refusals.
  - NegativeControl (`TestSlot_Odin_F04CookFormNegativeControl`): Mutate a reserved header byte on a copy of an accepted image. First confirm the original decodes, then require reserved_not_zero for the mutation.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_f04-cook-form.odin`, the referee compiles `main.odin` calling `run_f04 :: proc() -> Packet_Error` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f04-cook-form","op":"cook"|"decode","params":{"unit":"tabledemo","root":"RootConfig"},"input":...}` against `tables/examples/Tables.schema`), expecting one JSON response line on stdout and `.None` return.
- On `cook`, `input` is `{"value":<SPEC-TABLES §16 canonical JSON RootConfig object>}`; build the canonical little-endian `SCHMCOOK` Form-5 image (`SPEC-TABLES` §7) and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the `SCHMCOOK` header (magic `"SCHMCOOK"`, little-endian order byte `0x01`, layout digest matching `RootConfig`, all reserved header bytes zero, image/region/slice bounds, UTF-8/no-NUL strings, finite floats, and field/enum/union/range invariants per `SPEC-TABLES` §7) and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON RootConfig object>}` on valid input, or `{"ok":false,"reason":"<class>"}` (`foreign_order`, `reserved_not_zero`, `truncated`, `layout_unknown`, `wire_damaged`) on refusal, returning `.None`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
