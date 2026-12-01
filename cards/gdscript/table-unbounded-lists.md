---
language: gdscript
feature: table unbounded lists
slot: t08-table-unbounded-lists
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-4c2525e9-edba-4f29-abc9-328d6f710508
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_t08-table-unbounded-lists.go, internal/codegen/gdscript/runtime/slot_t08-table-unbounded-lists.gd, internal/codegen/gdscript/slot_t08-table-unbounded-lists_test.go
NEEDS: none
TEST: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T08TableUnboundedLists(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T08TableUnboundedLists(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=t08-table-unbounded-lists surface=table wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (t08-table-unbounded-lists: table unbounded lists).
- Spec: docs/SPEC-TABLES.md §3 lists.
- Count-then-elements; count bounded by declared limit before allocation.
- Hostile counts refuse, never allocate toward them.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_t08-table-unbounded-lists.go`: `slotT08TableUnboundedLists() (*Carrier, error)` — implement the Carrier codegen hook for this slot.
  2. `internal/codegen/gdscript/runtime/slot_t08-table-unbounded-lists.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_t08-table-unbounded-lists_test.go`:
  - Positive round-trip (`TestSlot_GDScript_T08TableUnboundedLists` — decode -> verify fields -> re-encode byte-identical): tables/lists, tables/widelist.
  - Refusal cases (`TestSlot_GDScript_T08TableUnboundedLists`): count limit+1;count exceeding remaining bytes.
  - NegativeControl (`TestSlot_GDScript_T08TableUnboundedListsNegativeControl`): Write count limit+1 in temp copy; refused without allocating. Run in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_t08-table-unbounded-lists.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside the standard slot hooks (`status()`, `vector_ops()`, `load_field`, `save_field`).
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"t08-table-unbounded-lists","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `t08-table-unbounded-lists`: `params` identifies `{"unit":"widelistdemo","root":"Wide"}` from `tables/widelist/Wides.schema`. `decode` takes `input.bytes` (Form-1 wire hex) and returns `{"ok":true,"value":<SPEC-TABLES §16 canonical Dictionary>}` (no `bits` on decode; base64 for `bytes`; decimal strings for `int64`/`uint64`/`int128`/`uint128` per §16; `{"&node":k,...}` / `{"&node":k}` for shared `*T` nodes in pre-order walk; materialize declared defaults on read). `encode` takes that canonical Dictionary in `input` and returns `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}` (eliding fields matching their §22.2 default/empty condition). Refusals: `{"ok":false,"reason":<class>}` (`wire_damaged`).

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
