---
language: gdscript
feature: floats and compressed floats
slot: p04-floats-compressed
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-3911f60d-5e41-479e-b0cc-3e1a7d618514
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
revision: 3
cases_sha256: 72304df4045516030b990b67bd2ac3a91330ce4ec1878a2ecc35b6ee902b185d
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_p04-floats-compressed.go, internal/codegen/gdscript/runtime/slot_p04-floats-compressed.gd, internal/codegen/gdscript/slot_p04-floats-compressed_test.go
NEEDS: none
TEST: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=p04-floats-compressed surface=packet wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (p04-floats-compressed: floats compressed).
- Spec: docs/SPEC.md §4.3; PACKET-WIRE-ALGORITHM §2.5 write, §3.4 read.
- float32/64: raw IEEE-754 bits; -0 and subnormals bit-exact; NaN and each infinity refused as non_finite_float on read.
- Compressed: steps=ceil(clamp((max-min)/res,1,4294967040)); wire_bits=bits_required(0,steps).
- Write: value checked finite and in [min,max] BEFORE quantizing; scaled rounds to f32 before +0.5; integer=floor(scaled+0.5) clamped to steps (quantization clamp only). At a representable upper endpoint the binary32 addition can round to steps+1; clamp the integer back to steps after the addition. No FMA.
- Read: integer>steps refuses; value=(integer/steps)*delta in f32, then +min.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_p04-floats-compressed.go`: `slotP04FloatsCompressed() (*Carrier, error)` — implement the Carrier codegen hook for this slot.
  2. `internal/codegen/gdscript/runtime/slot_p04-floats-compressed.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_p04-floats-compressed_test.go`:
  - Positive round-trip (`TestSlot_GDScript_P04FloatsCompressed` — decode -> verify fields -> re-encode byte-identical): the CompressedProbe declaration in examples/Wire.schema, testdata/wire/compressed_probe.bin and testdata/wire/compressed_probe.bits. Isolate that declaration when generating. Exercise third_party/serialize.py/conformance/float.txt, third_party/serialize.py/conformance/double.txt and third_party/serialize.py/conformance/compressed_float.txt. BenchPacket spans several packet slots and is outside this card.
  - Refusal cases (`TestSlot_GDScript_P04FloatsCompressed`): NaN bits;+Inf bits;compressed integer steps+1;off-range finite write.
  - NegativeControl (`TestSlot_GDScript_P04FloatsCompressedNegativeControl`): Write integer steps+1 into a compressed field copy; read must refuse. Run in a `t.TempDir()` copy and require failure.

The referee also invokes the generated packet API on one-field declarations of float32, float64 and float32 with compiler-checked min, max and resolution. On read it compares the actual floating member by IEEE bits. On write it sets the member to the input floating value and checks both emitted bytes and logical bit count. The referee supplies the schema and calls the generated New, Read and Write methods. Follow the BASE reader's named refusals for non-finite values, invalid compressed integers, truncation, padding and trailing data. A rejected generated write is observed as invalid_value. The existing integer-code transport below is still exercised. The referee performs these generated-API observations itself. Keep the `trial_observe` interface to the two operations documented below.

TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_p04-floats-compressed.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside `status()` and `vector_ops()`. The unrelated table hooks may retain their BASE definitions.
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"p04-floats-compressed","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `p04-floats-compressed`: `params` is `{"layout":"float32"}`, `{"layout":"float64"}`, or `{"layout":"compressed_float","min":"0","max":"10","resolution":"0.1"}`. For `float32`/`float64`, `decode` takes `input.bytes` (little-endian wire hex) and returns `{"ok":true,"value":{"bits":"<lowercase 8- or 16-hex IEEE-754 big-endian bit pattern>"}}` (preserving `-0.0` and subnormals); `encode` takes `input.bits` and returns `{"ok":true,"value":{"bytes":"<wire hex>","bits":32|64}}`; NaN/Inf on decode or encode returns `{"ok":false,"reason":"non_finite_float"}`; bad length returns `{"ok":false,"reason":"wire"}`. For `compressed_float`, `decode` returns `{"ok":true,"value":{"integer":"<dec step>","bits":<int>}}` and `encode` takes `input.integer` and returns `{"ok":true,"value":{"bytes":"<wire hex>","bits":<int>}}`; step above steps on decode or encode returns `{"ok":false,"reason":"compressed_above_steps"}`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
