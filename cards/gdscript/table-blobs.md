---
language: gdscript
feature: table blobs
slot: t05-table-blobs
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-14a7c069-7409-4dc9-943b-7e18bb94a12e
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 4
cases_sha256: 5474a02947d8582df8b8b15b1b1688d276a14a3757c55368af2f018fd57eeb9f
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_t05-table-blobs.go, internal/codegen/gdscript/runtime/slot_t05-table-blobs.gd, internal/codegen/gdscript/slot_t05-table-blobs_test.go
NEEDS: none
TEST: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T05TableBlobs(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T05TableBlobs(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=t05-table-blobs surface=table wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (t05-table-blobs: table blobs).
- Spec: docs/SPEC-TABLES.md §3 blobs.
- Blob = counted byte content under the table blob encoding (not the packet BYTES primitive).
- Parse lengths within the input before reading their payload.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_t05-table-blobs.go`: `slotT05TableBlobs() (*Carrier, error)` — implement the Carrier codegen hook for this slot.
  2. `internal/codegen/gdscript/runtime/slot_t05-table-blobs.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_t05-table-blobs_test.go`:
  - Use tables/blobs/Assets.schema for the Catalog trial. The runtime observation must support the public Catalog and Asset fields even with the sibling string and pointer slots unimplemented. Keep this support local to the slot; grade the generated Carrier separately on small declarations containing blob fields and optional foundation uint32 fields. Generate through the real compiler. For each generated table, saving a fresh value must elide its null blobs; loading and resaving a Form-1 input with null blobs must preserve a populated uint32. The Carrier may choose its member and descriptor representation. Nonempty blob graphs are exercised on the Catalog trial surface.
  - Use the blob_small, blob_empty, blob_equal_bytes and blob_shared instance rows in testdata/conformance/tables/MANIFEST.txt as public wire witnesses, including the wire-refused expectation for blob_shared. Exercise null, present-empty, equal-content distinct blob records and a repeated reference to one blob record. Serialize by reference identity. Mutate the actual blob reference index in a valid wire to make two fields share one blob. Compare the verdict with docs/SPEC-TABLES.md §2.5.
  - Run both named Go tests through headless Godot. For the NegativeControl mutate a temporary copy and require the intended refusal.


TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_t05-table-blobs.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside the standard slot hooks (`status()`, `vector_ops()`, `load_field`, `save_field`).
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"t05-table-blobs","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `t05-table-blobs`: `params` identifies `{"unit":"blobdemo","root":"Catalog"}` from `tables/blobs/Assets.schema`. `decode` takes `input.bytes` (Form-1 wire hex) and returns `{"ok":true,"value":<SPEC-TABLES §16 canonical Dictionary>}` (no `bits` on decode; base64 for `bytes`; decimal strings for `int64`/`uint64`/`int128`/`uint128` per §16; `{"&node":k,...}` / `{"&node":k}` for shared `*T` nodes in pre-order walk; materialize declared defaults on read). `encode` takes that canonical Dictionary in `input` and returns `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}` (eliding fields matching their §22.2 default/empty condition). Skip a well-framed undeclared scalar in Form 1. Structural damage, including a truncated unknown scalar or malformed unknown text, refuses wire_damaged. For Asset.kind (uint32), accept a stored uint8 or uint16 and preserve its unsigned value (§4). A known field stored with a valid incompatible wire kind, including a signed integer for Asset.kind, refuses kind_mismatch. A pointer to a wrong node type or an invalid node index refuses wire_damaged; two slots sharing one blob refuse blob_shared. Return refusals as `{"ok":false,"reason":<class>}`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
