---
language: gdscript
feature: table scalars
slot: t01-table-scalars
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-f730636b-2331-4828-8354-d1f8aae7e418
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_t01-table-scalars.go, internal/codegen/gdscript/runtime/slot_t01-table-scalars.gd, internal/codegen/gdscript/slot_t01-table-scalars_test.go
NEEDS: none
TEST: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T01TableScalars(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T01TableScalars(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=t01-table-scalars surface=table wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (t01-table-scalars: table scalars).
- Spec: docs/SPEC-TABLES.md §3 for the table wire and docs/SPEC-TABLES.md §4 for load reports.
- Table fields carry per-field references on the table wire (never the packet layout); follow §3 exactly.
- Read produces the §4 verdict (read/refused); reports.txt rows are the expectation.
- A refused case decodes nothing further; no partial value.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_t01-table-scalars.go`: `slotT01TableScalars() (*Carrier, error)` — implement the Carrier codegen hook for this slot.
  2. `internal/codegen/gdscript/runtime/slot_t01-table-scalars.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_t01-table-scalars_test.go`:
  - Use tables/t01pilot/Pilot.schema for the Form-1 trial. Exercise a signed negative value, a wide signed integer, and omission of a field whose value equals its nonzero default. Pilot.gamma is bounded to ±10000000000: choose a value outside int32 and spell it as a §16 decimal string.
  - Assert the individual scalar kind and payload bytes against docs/SPEC-TABLES.md and the decoded values before comparing re-encoded bytes. For a refusal, keep the field kind but truncate its declared span; a random bit flip can be a different valid scalar.
  - Run both named Go tests through headless Godot. For the NegativeControl mutate a temporary copy and require the intended refusal.


TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_t01-table-scalars.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside the standard slot hooks (`status()`, `vector_ops()`, `load_field`, `save_field`).
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"t01-table-scalars","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `t01-table-scalars`: `params` identifies `{"unit":"t01pilot","root":"Pilot"}` from `tables/t01pilot/Pilot.schema`. `decode` takes `input.bytes` (Form-1 wire hex) and returns `{"ok":true,"value":<SPEC-TABLES §16 canonical Dictionary>}` (no `bits` on decode; base64 for `bytes`; decimal strings for `int64`/`uint64`/`int128`/`uint128` per §16; `{"&node":k,...}` / `{"&node":k}` for shared `*T` nodes in pre-order walk; materialize declared defaults on read). `encode` takes that canonical Dictionary in `input` and returns `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}` (eliding fields matching their §22.2 default/empty condition). Refusals: `{"ok":false,"reason":<class>}` (`wire_damaged`).

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
