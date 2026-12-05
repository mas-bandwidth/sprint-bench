---
language: zig
feature: floats and compressed floats
slot: p04-floats-compressed
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 140e7c7e5289b1d53253a3d3c6552b5d8b2cc12972c0e38c02e39fb705f27444
canary: sprint-cards-4c4f3386-3501-47b3-b0a7-837b1ff9ea31
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_p04-floats-compressed.go, internal/codegen/zig/runtime/slot_p04-floats-compressed.zig, internal/codegen/zig/slot_p04-floats-compressed_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=p04-floats-compressed surface=packet wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (p04-floats-compressed: floats compressed).
- Spec: docs/SPEC.md §4.3; PACKET-WIRE-ALGORITHM §2.5 write, §3.4 read.
- float32/64: raw IEEE-754 bits; -0 and subnormals bit-exact; NaN and each infinity refused as non_finite_float on read.
- Compressed: the parameters fold in float32, every operand and every result rounded to float32: delta=f32(max)-f32(min); values=delta/f32(res); values is clamped to [1,4294967040]; steps=ceil(values); wire_bits=bits_required(0,steps), the bit length of steps (`ir.CompressedFloatParams` at BASE computes exactly this). A ratio that is not whole rounds UP (min 0, max 1, resolution 0.3: 4 steps in 3 bits), and a bound narrows to float32 first (max 16777217 is 16777216). docs/SPEC.md §4.6 refuses at compile time a declaration that needs the clamp; the runtime takes the triple it is given and applies the clamp as written.
- Write: value checked finite and in [min,max] BEFORE quantizing; scaled rounds to f32 before +0.5; integer=floor(scaled+0.5) clamped to steps (quantization clamp only). No FMA.
- Read: integer>steps refuses; value=(integer/steps)*delta in f32, then +min.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_p04-floats-compressed.go`: `emitFloatsCompressed(u *ir.Unit) error` — keep this hook's declared signature; it returns the error of the emitter. In the same file add the exported emitter `func EmitP04Floats(u *ir.Unit) (string, error)` and call it from the slot test. For a checked unit it returns one Zig source file. For every packet type of the unit (each `*ir.Struct` among `u.Files[i].Decls`) and every field of it that is a compressed float (`HasFloatRange`), the source declares `pub const <Type> = struct { pub const <field> = struct { pub const steps: u32 = <steps>; pub const bits: u32 = <wire_bits>; }; };`, one struct per such type holding one struct per compressed field, with steps and wire_bits folded as above from the field's `FMin`, `FMax` and `Resolution`. A bare float32/float64 field and a field of any other kind get no declaration. The referee calls `EmitP04Floats` on two units of its own (packet types of float32, float64, compressed float32 and integer fields; every type and field name is a plain identifier), compiles each returned source with Zig and reads the constants. Generate integration is out of scope.
  2. `internal/codegen/zig/runtime/slot_p04-floats-compressed.zig`: the pre-wired entry point (`pub fn run`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/zig/runtime.
- Shared corpus vectors to execute via `Run` (zig test) in `slot_p04-floats-compressed_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): testdata/wire/compressed_probe.bin/.bits (the `CompressedProbe` type in examples/Wire.schema); third_party/serialize.py/conformance/float.txt, third_party/serialize.py/conformance/double.txt and third_party/serialize.py/conformance/compressed_float.txt (the classic serialize corpora, docs/PACKET-WIRE-ALGORITHM.md §6 row 4). Do not use `bench_packet.bin`: its declaration is not in this tree and it needs bits, bool, uint64, align and array slots that have not landed.
  - Refusal cases:
  - NaN bits
  - +Inf bits
  - compressed integer steps+1
  - off-range finite write
  - NegativeControl (`TestSlot_Zig_P04FloatsCompressedNegativeControl`): Write integer steps+1 into a compressed field copy; read must refuse. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_p04-floats-compressed.zig`, the referee compiles `pub fn main() !void { try @import("slot_p04-floats-compressed.zig").run(); }` and feeds one JSON request line on stdin (`params`: `{"layout":"float32"}`, `{"layout":"float64"}`, or `{"layout":"compressed_float","min":"0","max":"10","resolution":"0.1"}`; the referee also passes other compressed triples in the same form, every one finite with max > min and resolution > 0, each bound and resolution a decimal string), expecting one JSON line on stdout.
- For `float32`/`float64`: `decode` reads little-endian `input.bytes` and prints `{"ok":true,"value":{"bits":"<lowercase 8- or 16-hex IEEE-754 big-endian raw bits>"}}`; `encode` reads `input.bits` and prints `{"ok":true,"value":{"bytes":"<little-endian wire hex>","bits":32|64}}`; NaN/Inf on either returns `{"ok":false,"reason":"non_finite_float"}`; wrong byte length returns `{"ok":false,"reason":"wire"}`.
- For `compressed_float`: `decode` reads `input.bytes` and prints `{"ok":true,"value":{"integer":"<dec step>","bits":<bits>}}`; `encode` reads `input.integer` and prints `{"ok":true,"value":{"bytes":"<wire hex>","bits":<bits>}}`; step index above steps on decode or encode prints `{"ok":false,"reason":"compressed_above_steps"}`; wrong byte length (the packet is exactly ceil(bits/8) bytes: a short one or one with a trailing whole byte) or nonzero high padding bits prints `{"ok":false,"reason":"wire"}`. Every refused input of the referee has exactly one of these faults.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
