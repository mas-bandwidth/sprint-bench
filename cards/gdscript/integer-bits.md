---
language: gdscript
feature: integer bits
slot: p02-int-bits
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: aac7d53718670b408e1cbe6dd769ad4bd3cd45691a6e04f6eae0a7e8d3d18279
canary: sprint-cards-f073b442-cbef-4bb3-928a-7eca57f70e6c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_p02-int-bits.go, internal/codegen/gdscript/runtime/slot_p02-int-bits.gd, internal/codegen/gdscript/slot_p02-int-bits_test.go
NEEDS: none
TEST: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P02IntBits(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P02IntBits(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=p02-int-bits surface=packet wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK (p02-int-bits: int bits).
- Spec: docs/SPEC.md §4.3, §4.6; PACKET-WIRE-ALGORITHM §1.1, §1.4, §2.4.
- bits(N): PUT_VALUE(value,N), N in [1,64]; wider than 32 splits low-32 first.
- bare intN/uintN: exactly N raw bits; signed casts to same-width unsigned first (sign-extension corrupts).
- Use only packet-legal field declarations for generated-code tests. `timestamp` is a table field at this BASE (docs/SPEC.md §4.13). bool: one bit. Exhaustion mid-field refuses (bits_read+n <= 8*num_bytes checked first).
- PUT_BITS/GET_BITS width is [1,32]; degenerate widths emit no call.
- Hooks to fill in:
  1. `internal/codegen/gdscript/slot_p02-int-bits.go`: `slotP02IntBits() (*Carrier, error)` — implement the Carrier codegen hook for this slot.
  2. `internal/codegen/gdscript/runtime/slot_p02-int-bits.gd`: `status()`, `vector_ops()`, and the runtime codec over `internal/codegen/gdscript/runtime` (pre-wired in `runtime/schema_slots.gd`).
- Shared corpus vectors to execute via `gdscriptrun (headless Godot 4.7.2)` in `slot_p02-int-bits_test.go`:
  - Positive round-trip (`TestSlot_GDScript_P02IntBits` — decode -> verify fields -> re-encode byte-identical): examples/Wire.schema (bits 9/33/64); testdata/wire/probebits.bin/.bits; testdata/wire/bench_bits.bin/.bits.
  - `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order, a group wider than 32 bits low 32 bits first. Decoding it must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values must reproduce the 20 bytes. Assert each field value, not only the bytes.
  - Isolate ProbeBits from the other declarations in Wire.schema. Its full-range sensor and nonce encode as 32 and 64 raw unsigned bits. Exercise their declared widths through the p02 surface while p03 is unimplemented.
  - Refusal cases (`TestSlot_GDScript_P02IntBits`): truncated final byte;write value not fitting declared width.
  - NegativeControl (`TestSlot_GDScript_P02IntBitsNegativeControl`): Truncate probebits by one byte in temp copy; reads past the end must refuse. Run in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED GODOT RUNTIME SURFACE).
- In `internal/codegen/gdscript/runtime/slot_p02-int-bits.gd`, implement `static func surface(name: String, args: Array) -> Variant` alongside the standard slot hooks (`status()`, `vector_ops()`, `load_field`, `save_field`).
- When `name == "trial_observe"`, `args[0]` is the parsed request `Dictionary` (`{"v":1,"slot":"p02-int-bits","op":"decode"|"encode","params":...,"input":...}`). Return the response `Dictionary` directly (`JSON.stringify` is called by the outer SceneTree harness; use GDScript `int` for `bits` so it serializes without `.0`).
- Contract for `p02-int-bits`: `params.schema.fields` lists ordered `{"name":"...","kind":"bits"|"uint","width":"<dec>"}` fields with caller-supplied field names. For example, the ordered names `["bits9","bits33","bits64","uint32","uint64"]` and widths `[9,33,64,32,64]` give 202 logical bits in 26 bytes. `decode` takes `input: {"bytes":"<lowercase hex>"}` and returns `{"ok":true,"value":{<name>:"<unsigned decimal string>", ...}}` (verifying exact packet length and zero high padding bits); `encode` takes those decimal strings in `input` and returns `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":<int>}}`. Use arbitrary-precision decimal/bit limbs so unsigned 64-bit values above `2^63 - 1` do not overflow Godot signed `int`. Refusals: `{"ok":false,"reason":"wire"}` or `"range"`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
