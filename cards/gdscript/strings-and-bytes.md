---
language: gdscript
feature: strings and bytes
slot: p06-strings-bytes
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-69c0f5a8-d01d-4ac5-9d62-44a318334ada
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_p06-strings-bytes.go, internal/codegen/gdscript/runtime/slot_p06-strings-bytes.gd, internal/codegen/gdscript/slot_p06-strings-bytes_test.go
NEEDS: none
TEST: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P06StringsBytes(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P06StringsBytes(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=p06-strings-bytes surface=packet wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (p06-strings-bytes: strings bytes).
- Spec: docs/SPEC.md §4.3, §5; PACKET-WIRE-ALGORITHM §1.3, §2.4, §3.3, §3.6.
- string(N)/bytes(N): PUT_RANGED(length,0,N) then PUT_BYTES with ALIGN inside the primitive; length 0 still aligns.
- Bulk [N]uint8 only at a proven byte boundary; counted arrays never bulk.
- Read: length outside [0,N] refuses; string then interior-0x00 check, then UTF-8 Table 3-7 (overlongs, surrogates, >10FFFF, 0xFE/0xFF refuse). bytes: neither check.
- Tail past used length never rewritten.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_p06-strings-bytes.go`: `slotP06StringsBytes() (*Carrier, error)` — implement the Carrier codegen hook for this slot.
  2. `internal/codegen/gdscript/runtime/slot_p06-strings-bytes.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_p06-strings-bytes_test.go`:
  - Positive round-trip (`TestSlot_GDScript_P06StringsBytes` — decode -> verify fields -> re-encode byte-identical): isolate Chat and Block from examples/Wire.schema. Check testdata/wire/chat.bin and testdata/wire/chat.bits, and run the records in third_party/serialize.py/conformance/string.txt and third_party/serialize.py/conformance/bytes.txt, including every refusal.
  - Refusal cases (`TestSlot_GDScript_P06StringsBytes`): interior 0x00 in used bytes;overlong UTF-8 0xC0 0xAF;length one above N.
  - NegativeControl (`TestSlot_GDScript_P06StringsBytesNegativeControl`): Insert 0x00 into used string bytes in temp copy; refused as interior null. Run in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_p06-strings-bytes.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside the standard slot hooks (`status()`, `vector_ops()`, `load_field`, `save_field`).
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"p06-strings-bytes","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `p06-strings-bytes`: `params` has `layout` (`"string"` or `"bytes"`) and `max` (decimal capacity). `encode` takes `input.bytes` (payload hex) and returns `{"ok":true,"value":{"bytes":"<packet hex>","bits":<int>}}`; `decode` takes `input.bytes` (packet hex) and returns `{"ok":true,"value":{"bytes":"<payload hex>","bits":<int>}}` with an additional `value.text` string for successful string decodes. A refusal returns `{"ok":false,"reason":"<class>"}`. Classes: `length_out_of_range`, `interior_null`, `invalid_utf8`, `wire`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
