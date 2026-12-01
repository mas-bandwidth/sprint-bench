---
language: zig
feature: table fixed and counted arrays
slot: t07-table-fixed-counted-arrays
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-c7f138c6-f88f-43ae-8801-ec71d1e2c29a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_t07-table-fixed-counted-arrays.go, internal/codegen/zig/runtime/slot_t07-table-fixed-counted-arrays.zig, internal/codegen/zig/slot_t07-table-fixed-counted-arrays_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=t07-table-fixed-counted-arrays surface=table wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (t07-table-fixed-counted-arrays: table fixed counted arrays).
- Spec: docs/SPEC-TABLES.md §3 arrays.
- Fixed arrays: no count. Counted arrays: count bounded before iteration.
- Tail past used count keeps prior storage.
- At this BASE, `internal/codegen/zig/zig.go` defines `Generate`, which emits a skeleton and never calls `emitTableFixedCountedArrays`. The shared generator is outside PATHS. This card covers the public native slot and a local emission helper exercised by the slot test. The referee compiles the runtime file directly. Generate integration is out of scope.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_t07-table-fixed-counted-arrays.go`: `emitTableFixedCountedArrays(u *ir.Unit) error` — keep this hook's declared signature. Put the IR-driven emission helper in this Go file and call the helper from the slot test.
  2. `internal/codegen/zig/runtime/slot_t07-table-fixed-counted-arrays.zig`: the pre-wired entry point (`pub fn run`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/zig/runtime.
- Shared corpus vectors to execute via `Run` (zig test) in `slot_t07-table-fixed-counted-arrays_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): tables/lists, tables/stream.
  - Refusal cases:
  - count max+1
  - fixed array truncated one element
  - NegativeControl (`TestSlot_Zig_T07TableFixedCountedArraysNegativeControl`): Set count to max+1 in temp copy; refused before iterating. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_t07-table-fixed-counted-arrays.zig`, the referee compiles `pub fn main() !void { try @import("slot_t07-table-fixed-counted-arrays.zig").run(); }` (`zig build-exe main.zig -lc -O ReleaseSafe`) and feeds one UTF-8 JSON request line on stdin (`params`: `{"unit":"streamdemo","root":"Feed"}` from `tables/stream/Stream.schema` and `{"unit":"t07pilot","root":"Basket"}` from `tables/t07pilot/Basket.schema`), expecting one JSON response line on stdout.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (`SPEC-TABLES` §§2–4) and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` on decode; base64 for `bytes`; decimal strings for 64/128-bit integers per §16; `{"&node":k,...}` / `{"&node":k}` when a `*T` target is shared across multiple pointer slots in pre-order walk; materialize declared defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding fields matching their §22.2 default/empty condition) and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, print `{"ok":false,"reason":"<class>"}` (`count_over_bound`, `wire_damaged`).

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
