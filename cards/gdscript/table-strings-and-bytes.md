---
language: gdscript
feature: table strings and bytes
slot: t04-table-strings-bytes
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-51b3225a-7245-429f-b0a8-16335f8fc845
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_t04-table-strings-bytes.go, internal/codegen/gdscript/runtime/slot_t04-table-strings-bytes.gd, internal/codegen/gdscript/slot_t04-table-strings-bytes_test.go
NEEDS: none
TEST: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=t04-table-strings-bytes surface=table wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (t04-table-strings-bytes: table strings bytes).
- Spec: docs/SPEC-TABLES.md §3 strings/bytes.
- String: interior-null then UTF-8 over used bytes only. Bytes: neither check.
- Length outside bound refuses before payload.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_t04-table-strings-bytes.go`: `slotT04TableStringsBytes() (*Carrier, error)` — implement the Carrier codegen hook for this slot.
  2. `internal/codegen/gdscript/runtime/slot_t04-table-strings-bytes.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_t04-table-strings-bytes_test.go`:
  - Use tables/t04pilot/Note.schema for the Form-1 trial and exercise escaped UTF-8 text, binary bytes including NUL, and the default seq of 7. Scope the generated-field test to string and bytes fields. The trial adapter must handle the declared scalar directly when t01 and t17 are absent.
  - Check the declared string length, UTF-8 and interior-NUL validation independently from bytes, which accept arbitrary octets. A mutation confined to the used text must preserve outer framing.
  - Run both named Go tests through headless Godot. For the NegativeControl mutate a temporary copy and require the intended refusal.


TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_t04-table-strings-bytes.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside the standard slot hooks (`status()`, `vector_ops()`, `load_field`, `save_field`).
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"t04-table-strings-bytes","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `t04-table-strings-bytes`: `params` identifies `{"unit":"t04pilot","root":"Note"}` from `tables/t04pilot/Note.schema`. `decode` takes `input.bytes` (Form-1 wire hex) and returns `{"ok":true,"value":<SPEC-TABLES §16 canonical Dictionary>}` (no `bits` on decode; base64 for `bytes`; decimal strings for `int64`/`uint64`/`int128`/`uint128` per §16; `{"&node":k,...}` / `{"&node":k}` for shared `*T` nodes in pre-order walk; materialize declared defaults on read). `encode` takes that canonical Dictionary in `input` and returns `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}` (eliding fields matching their §22.2 default/empty condition). Refusals: `{"ok":false,"reason":<class>}` (`wire_damaged`). Report malformed UTF-8, an interior NUL and truncated table wire as `wire_damaged` at the trial boundary. The field codec may retain its finer diagnostic internally. Descriptor default values must be legal GDScript constant expressions; construct packed arrays at runtime when necessary.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
