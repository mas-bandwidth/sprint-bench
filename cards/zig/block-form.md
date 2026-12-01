---
language: zig
feature: block form
slot: f03-block-form
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-cb883437-2c10-4457-899b-7a34ba635174
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_f03-block-form.go, internal/codegen/zig/runtime/slot_f03-block-form.zig, internal/codegen/zig/slot_f03-block-form_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_F03BlockForm(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_F03BlockForm(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=f03-block-form surface=fixed wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (f03-block-form: block form).
- Spec: docs/FIXED-FORM-ALGORITHM.md — implement this slot's construct on the packet/table/fixed wire exactly as the spec states it, with every refusal the spec names.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_f03-block-form.go`: `emitBlockForm(u *ir.Unit) error` — emit this construct for the generated Zig surface.
  2. `internal/codegen/zig/runtime/slot_f03-block-form.zig`: the pre-wired `run` entry — implement the runtime surface for this construct over the foundation packet runtime.
- Shared corpus vectors to execute via `zigrun` (zig test) in `slot_f03-block-form_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): the corpus instances for this construct under examples/, examples128/, tables/, testdata/golden/ and testdata/conformance/ as the spec for this slot names them.
  - Refusal cases: truncated wire, out-of-range counts/lengths/offsets, and this construct's named refusals.
  - NegativeControl (`TestSlot_Zig_F03BlockFormNegativeControl`): plant one concrete mutation in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_f03-block-form.zig`, the referee compiles `pub fn main() !void { try @import("slot_f03-block-form.zig").run(); }` (`zig build-exe main.zig -lc -O ReleaseSafe`) and feeds one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f03-block-form","op":"decode","params":{"unit":"blockdemo","root":"PaddedFrame"},"input":{"bytes":"<lowercase hex>"}}` against `tables/block/Padded.schema`), expecting one JSON line on stdout.
- Validate the Form-4 block header, layout digest, projection/row bounds, stride, UTF-8/no-NUL strings, and finite floats (`SPEC-TABLES` §§19.1–19.4). On valid input, print `{"ok":true,"value":{"dump":"<canonical block dump ending with \n>"}}` matching `testdata/conformance/tables/block/block_padded.dump`. On any header/digest/extent/field violation, print `{"ok":false,"reason":"bad_layout"}`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
