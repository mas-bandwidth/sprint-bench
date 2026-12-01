---
language: zig
feature: cook form
slot: f04-cook-form
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-45dac495-57ed-4316-92a8-527d400cf7e5
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_f04-cook-form.go, internal/codegen/zig/runtime/slot_f04-cook-form.zig, internal/codegen/zig/slot_f04-cook-form_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_F04CookForm(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_F04CookForm(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=f04-cook-form surface=fixed wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (f04-cook-form: cook form).
- Spec: docs/FIXED-FORM-ALGORITHM.md — implement this slot's construct on the packet/table/fixed wire exactly as the spec states it, with every refusal the spec names.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_f04-cook-form.go`: `emitCookForm(u *ir.Unit) error` — emit this construct for the generated Zig surface.
  2. `internal/codegen/zig/runtime/slot_f04-cook-form.zig`: the pre-wired `run` entry — implement the runtime surface for this construct over the foundation packet runtime.
- Shared corpus vectors to execute via `zigrun` (zig test) in `slot_f04-cook-form_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): the corpus instances for this construct under examples/, examples128/, tables/, testdata/golden/ and testdata/conformance/ as the spec for this slot names them.
  - Refusal cases: truncated wire, out-of-range counts/lengths/offsets, and this construct's named refusals.
  - NegativeControl (`TestSlot_Zig_F04CookFormNegativeControl`): plant one concrete mutation in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_f04-cook-form.zig`, the referee compiles `pub fn main() !void { try @import("slot_f04-cook-form.zig").run(); }` (`zig build-exe main.zig -lc -O ReleaseSafe`) and feeds one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f04-cook-form","op":"cook"|"decode","params":{"unit":"tabledemo","root":"RootConfig"},"input":...}` against `tables/examples/Tables.schema`), expecting one JSON response line on stdout.
- On `cook`, `input` is `{"value":<SPEC-TABLES §16 canonical JSON RootConfig object>}`; build the canonical little-endian `SCHMCOOK` Form-5 image (`SPEC-TABLES` §7) and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the `SCHMCOOK` header (magic `"SCHMCOOK"`, little-endian order byte `0x01`, layout digest matching `RootConfig`, all reserved header bytes zero, image/region/slice bounds, UTF-8/no-NUL strings, finite floats, and field/enum/union/range invariants per `SPEC-TABLES` §7) and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON RootConfig object>}` on valid input, or `{"ok":false,"reason":"<class>"}` (`foreign_order`, `reserved_not_zero`, `truncated`, `layout_unknown`, `wire_damaged`) on refusal.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
