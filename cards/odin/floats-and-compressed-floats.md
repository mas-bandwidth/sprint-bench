---
language: odin
feature: floats and compressed floats
slot: p04-floats-compressed
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
revision: 2
canary: sprint-cards-1d0c7920-c3c4-4fab-a93e-b85f5d49ffdb
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 54eb9bf8b55376ee2c324401f1883a051da3f75c24082ae91a0f302a578a8ce7
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_p04-floats-compressed.go, internal/codegen/odin/runtime/slot_p04-floats-compressed.odin, internal/codegen/odin/slot_p04-floats-compressed_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=p04-floats-compressed surface=packet wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (p04-floats-compressed: floats compressed).
- Spec: docs/SPEC.md §4.3; PACKET-WIRE-ALGORITHM §2.5 write, §3.4 read.
- float32/64: raw IEEE-754 bits; -0 and subnormals bit-exact; NaN and each infinity refused as non_finite_float on read.
- Compressed: steps=ceil(clamp((max-min)/res,1,4294967040)); wire_bits=bits_required(0,steps).
- Write: value checked finite and in [min,max] BEFORE quantizing; scaled rounds to f32 before +0.5; integer=floor(scaled+0.5) clamped to steps (quantization clamp only). No FMA.
- Read: integer>steps refuses; value=(integer/steps)*delta in f32, then +min.
- At BASE, Generate emits the foundation skeleton and the slot hook returns only error. Exercise an IR-driven helper from the slot test when checking generated code. The trial compiles the slot runtime directly.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_p04-floats-compressed.go`: `emitFloatsCompressed(u *ir.Unit) error` — emit this construct for the generated Odin surface.
  2. `internal/codegen/odin/runtime/slot_p04-floats-compressed.odin`: the pre-wired entry point (`run_p04`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/odin/runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_p04-floats-compressed_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): testdata/wire/compressed_probe.bin/.bits (the `CompressedProbe` type in examples/Wire.schema); third_party/serialize.py/conformance/float.txt, third_party/serialize.py/conformance/double.txt and third_party/serialize.py/conformance/compressed_float.txt (the classic serialize corpora, docs/PACKET-WIRE-ALGORITHM.md §6 row 4). Do not use `bench_packet.bin`: its declaration is not in this tree and it needs bits, bool, uint64, align and array slots that have not landed.
  - Refusal cases:
  - NaN bits
  - +Inf bits
  - compressed integer steps+1
  - off-range finite write
  - NegativeControl (`TestSlot_Odin_P04FloatsCompressedNegativeControl`): Write integer steps+1 into a compressed field copy; read must refuse. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_p04-floats-compressed.odin`, the referee compiles `main.odin` calling `run_p04 :: proc() -> Packet_Error` with one JSON request line on stdin (`params`: `{"layout":"float32"}`, `{"layout":"float64"}`, or `{"layout":"compressed_float","min":"0","max":"10","resolution":"0.1"}`), expecting one JSON line on stdout and `.None` return.
- For `float32`/`float64`: `decode` reads little-endian `input.bytes` and prints `{"ok":true,"value":{"bits":"<lowercase 8- or 16-hex IEEE-754 big-endian raw bits>"}}`; `encode` reads `input.bits` and prints `{"ok":true,"value":{"bytes":"<little-endian wire hex>","bits":32|64}}`; NaN/Inf returns `{"ok":false,"reason":"non_finite_float"}`; bad byte length returns `{"ok":false,"reason":"wire"}`.
- For `compressed_float`: `decode` prints `{"ok":true,"value":{"integer":"<dec step>","bits":<bits>}}`; `encode` prints `{"ok":true,"value":{"bytes":"<wire hex>","bits":<bits>}}`; step index above steps on decode or encode prints `{"ok":false,"reason":"compressed_above_steps"}`; bad wire prints `{"ok":false,"reason":"wire"}`.

TRIAL ADDITIONS FOR REVISION 2.
- Use the existing `emitFloatsCompressed(u *ir.Unit) error` hook to check each compressed packet field's step count. Return nil when the count matches the declared triple and an error when it differs. The trusted adapter calls that hook with a packet field in `u.Structs` and `u.Files`; its fields and items describe the same declaration. No additional exported Go function is required.
- The Odin runtime also accepts layout `compressed_value` with the same decimal min, max and resolution. On encode, input.bits is eight hexadecimal digits giving the binary32 value; return ok with value.integer as a decimal step string. On decode, input.integer is a decimal step string; return ok with value.bits as eight lowercase hexadecimal digits giving the reconstructed binary32 value. Use `non_finite_float` for a non-finite input or reconstruction and `compressed_above_steps` for an out-of-range finite input or step. Round each arithmetic operation to binary32, including narrowing each parameter before deriving delta, steps and normalized position. Other layouts retain their existing transport.
- Valid parameter triples can yield nonintegral ratios. Round the clamped ratio upward before calculating bit width. The driver may vary the parameter triple and supply exact endpoints, interior binary32 values and values outside the interval.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
