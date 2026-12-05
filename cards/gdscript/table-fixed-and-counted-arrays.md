---
language: gdscript
feature: table fixed and counted arrays
slot: t07-table-fixed-counted-arrays
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-834c2bb0-a7f9-448e-9645-741c8a324d81
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 8ae0ba9749eec9cbeccc9614917a08858ac6265f93785bce4c0025881d3f6af1
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_t07-table-fixed-counted-arrays.go, internal/codegen/gdscript/runtime/slot_t07-table-fixed-counted-arrays.gd, internal/codegen/gdscript/slot_t07-table-fixed-counted-arrays_test.go
NEEDS: none
TEST: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=t07-table-fixed-counted-arrays surface=table wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (t07-table-fixed-counted-arrays: table fixed counted arrays).
- Spec: docs/SPEC-TABLES.md §3 arrays.
- On the Form-1 wire both fixed and counted arrays carry the element kind and an element count within the field length. Require exactly the declared count for a fixed array and the inclusive Min..Max for a counted array before iterating; also require the elements to fit the enclosing field.
- Decode starts with a fresh Basket, as the BASE generator's Load method does. Return only the counted array's live elements.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_t07-table-fixed-counted-arrays.go`: `slotT07TableFixedCountedArrays() (*Carrier, error)` — return a non-nil Carrier with a registered table:array TableCodec and a callable Default member as required by table.go. The referee checks this registration independently of the Godot runtime surface. It also calls Default on the Basket declaration's `items` and `slots` fields, emits those two members through it in their ordinary table module, and constructs a fresh Basket in headless Godot: `items` must be an integer array holding exactly its minimum count of zeros (two) and `slots` an integer array of three zeros. Any GDScript expression that produces those arrays is accepted.
  2. `internal/codegen/gdscript/runtime/slot_t07-table-fixed-counted-arrays.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_t07-table-fixed-counted-arrays_test.go`:
  - Positive round-trip (`TestSlot_GDScript_T07TableFixedCountedArrays` — decode -> verify fields -> re-encode byte-identical): tables/t07pilot/Basket.schema. Use signed elements, a non-default label, and counts at both bounds. The scope is scalar fixed and counted arrays; the other slots for unions and pointer graphs are independent.
  - Refusal cases (`TestSlot_GDScript_T07TableFixedCountedArrays`): count max+1;fixed array truncated one element.
  - NegativeControl (`TestSlot_GDScript_T07TableFixedCountedArraysNegativeControl`): Set count to max+1 in temp copy; refused before iterating. Run in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_t07-table-fixed-counted-arrays.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside the standard slot hooks (`status()`, `vector_ops()`, `load_field`, `save_field`).
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"t07-table-fixed-counted-arrays","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `t07-table-fixed-counted-arrays`: `params` identifies `{"unit":"t07pilot","root":"Basket"}` from `tables/t07pilot/Basket.schema`. `decode` takes `input.bytes` (Form-1 wire hex) and returns `{"ok":true,"value":<SPEC-TABLES §16 canonical Dictionary>}` (materialize the declared defaults; return no bit count on decode). `encode` takes that canonical Dictionary in `input` and returns `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}` (eliding fields matching their §22.2 default/empty condition). Refusals: `{"ok":false,"reason":<class>}` (`count_over_bound`, `wire_damaged`).

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
