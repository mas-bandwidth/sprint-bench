---
language: zig
feature: fixed form core
slot: f01-fixed-form-core
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
revision: 2
canary: sprint-cards-2dd350be-c55e-4869-8be9-efbcae797c36
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_f01-fixed-form-core.go, internal/codegen/zig/runtime/slot_f01-fixed-form-core.zig, internal/codegen/zig/slot_f01-fixed-form-core_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_F01FixedFormCore(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_F01FixedFormCore(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=f01-fixed-form-core surface=fixed wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (f01-fixed-form-core: fixed form core).
- Spec: docs/FIXED-FORM-ALGORITHM.md form-3 core; internal/fixedvector.
- Fixed layout: fields at settled offsets in layout order through the fixed frame skeleton.
- Layout identity from the unit's lock/lineage, never from wire bytes; unheld layouts refuse.
- This slot is the base the other fixed slots NEED.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_f01-fixed-form-core.go`: `emitFixedFormCore(u *ir.Unit) error` — emit this construct for the generated Zig surface.
  2. `internal/codegen/zig/runtime/slot_f01-fixed-form-core.zig`: the pre-wired entry point (`pub fn run`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/zig/runtime.
- Shared corpus vectors to execute via `Run` (zig test) in `slot_f01-fixed-form-core_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): internal/fixedvector vectors; tables/block fixed instances.
  - Refusal cases:
  - layout identity not in lock
  - frame truncated one byte
  - NegativeControl (`TestSlot_Zig_F01FixedFormCoreNegativeControl`): Truncate a fixed frame in temp copy; refused, never zero-filled. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_f01-fixed-form-core.zig`, the referee compiles `pub fn main() !void { try @import("slot_f01-fixed-form-core.zig").run(); }` (`zig build-exe main.zig -lc -O ReleaseSafe`) and feeds one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f01-fixed-form-core","op":"decode"|"encode","params":{"unit":"tblv1","root":"Cfg"},"input":...}` against `test/tables/V1.schema`), expecting one JSON response line on stdout.
- The referee's build directory holds only the files of `internal/codegen/zig/runtime/` (copied flat, `packet.zig` and `root.zig` included) and its own `main.zig`. No schema compiler runs there and nothing `emitFixedFormCore` generates is present: `slot_f01-fixed-form-core.zig` may `@import` only `std` and files committed in that runtime directory, and must itself carry everything `run` needs to serve `tblv1`/`Cfg` — the `Cfg` layout bytes, its 8-byte layout digest, record width and field offsets as constants in the runtime file. Take those values from the compiler's IR for `test/tables/V1.schema` at this commit while you work (never from wire bytes), and have the Go test check the committed constants against the IR so they cannot drift.
- Stdout carries exactly one line per request: the one JSON object, then a single `\n` as the last byte. A second newline anywhere (a blank line, a pretty-printed object), any text other than that one JSON value, a nonzero exit or a panic is a failed case.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-3 fixed-form header (`0x03` form byte, reserved zero bytes, 8-byte layout digest matching current `Cfg`), exact record width, and field/enum/union/UTF-8/bounds invariants (`docs/FIXED-FORM-ALGORITHM.md`, `SPEC-TABLES` §18), and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` on decode; omit unset `?T` optionals per §16; enum names as strings; enum-keyed `[Slot]...` arrays as `{"Alpha":...,"Beta":...,"Gamma":...,"Delta":...}`; union as `{"<arm>":<arm value>}`).
- On `encode`, `input` is that `SPEC-TABLES` §16 canonical JSON object; write canonical Form-3 fixed-form bytes and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, print `{"ok":false,"reason":"<class>"}` (`truncated`, `layout_unknown`, `wire_damaged`).

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
