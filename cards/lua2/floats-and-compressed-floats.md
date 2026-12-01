---
language: lua2
feature: floats and compressed floats
slot: p04-floats-compressed
base: e44817ab4e08228cb2e42533e71db74a309d5bb7
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-16fb0395-830f-4987-a74f-da6847dd6561
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e44817ab4e08228cb2e42533e71db74a309d5bb7
PATHS: internal/codegen/lua2/slot_p04-floats-compressed.go, internal/codegen/lua2/runtime/slot_p04-floats-compressed.lua, internal/codegen/lua2/slot_p04-floats-compressed_test.go, compiler/carries_lua2_p04-floats-compressed.go
NEEDS: none
TEST: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/lua2/
DONE-WHEN: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/lua2/
TAGS: lang=lua2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=e44817ab4e08228cb2e42533e71db74a309d5bb7

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above. The `lua2` target is the clean-room Lua 5.4 target of the schema compiler, gated behind the build tag `schema_leg_lua2` in package `internal/codegen/lua2` (docs/PORT-LUA2.md). The foundation carries `bool` and bare `int8..int64`/`uint8..uint64` on the packet wire and the Form-1 and fixed table frames; every slot is pre-wired as a stub. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/lua2/slot_p04-floats-compressed.go` only calls `registerSlot("p04-floats-compressed")`. `Generate` (in the shared `internal/codegen/lua2/lua2.go`, outside PATHS) refuses every float field in `classifyScalar` ("uses an unported construct"), and a slot hook cannot change that. This card therefore does not reach `Generate`: keep the registration, and change the Go file only if your test needs an unexported helper there.
- `internal/codegen/lua2/runtime/slot_p04-floats-compressed.lua` is a three-line comment stub. It is used in two ways, and must work in both:
  1. `buildRuntime()` (`internal/codegen/lua2/runtime.go`) splices every `runtime/*.lua` file, in file-name order, verbatim into the generated `schema_lua2_runtime.lua`, just before that module's final `return M`, all in the one chunk of that module. There `M` is the runtime module table, and `M.refuse(reason)`, `M.invalid(reason)`, `M.BitWriter`, `M.BitReader`, `M.f32Finite(bits)` and `M.f64Finite(bits)` are in scope (see `runtimeLua` in runtime.go): `w:putBits(v, n)` (n in 1..32), `w:putValue(v, n)` and `r:getValue(n)` (n in 1..64, low 32 bits first), `r:getBits(n)`, `r.bits_read`, `w.bits_written`, `w:flush()`, `w:bytes()` and `r:finish()`. A global function the slot file defines becomes a global of the Lua state that `require`s the runtime.
  2. The trial driver loads the same file on its own (see the contract below), where none of those runtime locals exist.
  So the file must be self-contained at top level: it may use runtime helpers only inside `if M ~= nil then ... end`, and it must not break the spliced runtime. Use `p04_`-prefixed names for everything it defines at top level (other slots' files share that chunk and that global namespace; a solved p03 file defines the globals `encode`/`decode`; at this base it is still a comment stub). The foundation suite (`go test -tags schema_leg_lua2 -skip TestSlot_ ./internal/codegen/lua2/`) must stay green.
- `compiler/carries_lua2_p04-floats-compressed.go` stays as it is. No carry key in `compiler/carries.go` names a packet float.
- `internal/codegen/lua2/foundation_test.go` (same package and build tag) already provides `lua2run(t, dir)` (runs `lua driver.lua` in `dir` and fails the test on any Lua error), `repoPath(t, rel)`, `readHexFile(t, rel)` (lowercase hex of a repository file) and `readBitsFile(t, rel)`. `runtimeStubs` (runtime.go) embeds `runtime/*.lua`. In Lua, `rt.hex(s)` and `rt.toHex(b)` convert between hex and byte strings.

## THE STANDARD

- docs/SPEC.md §4.3; docs/PACKET-WIRE-ALGORITHM.md §2.4 (`float32`/`float64` rows), §2.5 (compressed float write), §3.3 (`float32`/`float64` rows), §3.4 (compressed float read).
- `float32`/`float64`: the raw IEEE-754 bit pattern as 32 / 64 bits (a 64-bit pattern low 32-bit group first, so the bytes are the pattern in little-endian order). `-0` and subnormals stay bit exact. A pattern whose exponent field is all ones (NaN of any payload or sign, either infinity) refuses as `non_finite_float`, on read and on write.
- Compressed `float32 | min, max, resolution`: constants in float32 arithmetic, every operation rounded to float32: `delta = f32(f32(max) - f32(min))`, `values = f32(delta / f32(res))` clamped to [1, 4294967040], `steps = ceil(values)`, `wire_bits = bits_required(0, steps)` (the bit length of `steps`).
- The steps clamp: docs/SPEC.md §4.6 and docs/PACKET-WIRE-ALGORITHM.md §2.5 say a triple that is not finite in float32 or that needs the [1, 4294967040] clamp does not compile; that compile-time refusal is the compiler's, not this card's. This standalone runtime takes the triple as given and applies the clamp as a runtime fold, as `compressed_float.txt`'s clamped records (`compressed-float-values-clamped-*`) pin.
- Write (quantize): round the value to float32 first (it is a float32 field), then it must be finite and in [f32(min), f32(max)] BEFORE quantizing (Lua refuses in every build). Then, each step rounded to float32: `normalized = (value - min) / delta`, `scaled = normalized * steps`, then `integer = floor(f32(scaled + 0.5))` (the sum rounds to float32 too: PACKET-WIRE-ALGORITHM §2.5's pseudocode shows only `scaled` rounded, but `compressed_float.txt`'s writer vectors need the sum rounded as well, e.g. 0.005 over [0,10] at 0.01 is step 1, not 0), and `if integer > steps then integer = steps` (the quantization clamp only, never a value clamp). `PUT_BITS(integer, wire_bits)`.
- Read: `integer = GET_BITS(wire_bits)`; `integer > steps` refuses. Value, each step rounded to float32 (docs/PACKET-WIRE-ALGORITHM.md §3.4): `normalized = f32(integer / f32(steps))`, `scaled = f32(normalized * delta)`, then `value = f32(scaled + f32(min))`. A decoded value that is not finite in float32 refuses as `non_finite_float`.
- Lua's numbers are doubles and each operator rounds once (no fused multiply-add). Round a double to float32 with `string.unpack("<f", string.pack("<f", x))`; get a float32 bit pattern with `string.unpack("<I4", string.pack("<f", x))` and a float from one with `string.unpack("<f", string.pack("<I4", bits))`.
- Do not hardcode fixture bytes in the runtime or the test: read every golden and every corpus file at test time.

## THE TASK

Corpus (all present at BASE):

- `testdata/wire/compressed_probe.bin` (3 bytes; `testdata/wire/compressed_probe.bits` holds `24`) is the `CompressedProbe` type of `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (steps 1000, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (steps 10000, 14 bits), LSB-first. Its integers are boundary 1 and offset 142.
- `third_party/serialize.py/conformance/float.txt`, `double.txt` and `compressed_float.txt` (docs/PACKET-WIRE-ALGORITHM.md §6 row 4). Records are separated by blank lines; `#` lines are comments. Each record is one line per key, the key first, then a space: `operation float`, `name float-one`, `param min = 0` (compressed records have `param min`, `param max`, `param res`, each `= ` a decimal), `bytes 00 00 80 3F` (space-separated uppercase hex pairs; the line is just `bytes` when the stream is empty), then either `expect bits = 0x3F800000` plus `consumed 32` (bits read), or `expect refused REASON`; optional `writer canonical` lines can be ignored. Some compressed records also have `writer_input bits = 0x3BA3D70A` (the float32 pattern of a value that a writer quantizes to that record's bytes). Use only the records whose `operation` is `float`, `double` or `compressed_float` (skip `operation sequence`). The corpus reasons are this card's tokens (below): `past_end`, `value_out_of_range`, `non_finite_float`. Every accepted record's `bytes` are exactly `ceil(consumed / 8)` bytes with zero unused high bits. The compressed `param min`/`max`/`res` values are decimal strings (some above 2^63, which `tonumber` turns into floats).

Tests, in `internal/codegen/lua2/slot_p04-floats-compressed_test.go` (each writes three files into `t.TempDir()` and then calls `lua2run`: the one file `Generate(&ir.Unit{Package: "p04"})` returns, the runtime, under its map key `schema_lua2_runtime.lua`; the slot file, read from `repoPath(t, "internal/codegen/lua2/runtime/slot_p04-floats-compressed.lua")` and written as `slot_p04-floats-compressed.lua`; and a `driver.lua` the test writes itself; the driver sets `package.path = "./?.lua;" .. package.path`, `require`s `schema_lua2_runtime`, and loads the slot file on its own with `loadfile(path, "t", env)` exactly as the referee does):

- `TestSlot_Lua2_P04FloatsCompressed`:
  - `compressed_probe.bin`: read both fields in order over `M.BitReader` with your compressed-float read, assert integers 1 and 142, `bits_read` equal to the `.bits` count and a clean `r:finish()`; write both back over `M.BitWriter` and require the same bytes and bit count. (`M.BitWriter.new()` and `M.BitReader.new(data, num_bytes)` construct them; call `w:flush()` before `w:bytes()`.)
  - Every `float` / `double` record: an accepted record decodes (`p04_decode_float32/64`) to its `expect bits` and those bits encode back to its `bytes`; a `non_finite_float` record refuses on decode and its bit pattern refuses on encode; a `past_end` record decodes to `"past_end"`.
  - Every `compressed_float` record: an accepted record decodes (`p04_decode_compressed`) to a step whose `bits` result equals `consumed`, whose dequantized float32 pattern (`p04_dequantize`) equals `expect bits`, and which encodes (`p04_encode_compressed`) back to the record's `bytes`; a refused record gives its own reason (the `non_finite_float` record from the decode). Each `writer_input` value (its float32 pattern turned into a float) quantizes with `p04_quantize`, the slot file's own test-only function (see the contract), to the record's step.
  - Refusals: float32 NaN bits `7fc00000` and +Inf bits `7f800000` refuse as `non_finite_float` on decode (as wire bytes) and on encode; for `[0, 10]` at resolution `0.01`, step 1001 refuses on decode as `value_out_of_range` and on encode as `invalid_value`, and quantizing 10.5, -0.25 or NaN refuses as `invalid_value`.
- `TestSlot_Lua2_P04FloatsCompressedNegativeControl`: copy `compressed_probe.bin` into `t.TempDir()`, overwrite the copy's first field (its low 10 bits) with steps + 1 = 1001 while keeping the second field's bits, and require the read of that copy to refuse. Removing the `integer > steps` check must turn this test red.

## REFUSAL TOKENS

Every refusal this card's public functions return is a lowercase string. The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`, cited below; verify with `grep -nw` at BASE); docs/PACKET-WIRE-ALGORITHM.md says only REFUSE and docs/SPEC.md §5.1 rows 2, 4 and 8 say only "refused". SPEC §5.1 row 10's recommended read-side `out_of_range` is not what the referee accepts. For a write, this card's contract uses `invalid_value`, SPEC §5.1 row 10's write-side name for an off-range compressed or ranged float (docs/SPEC.md line 2645), for a compressed value that is NaN, infinite or outside [min, max] (row 10's own case) and for a step above steps; the spec does not itself name a reason for a step index.

| token | when | where at BASE |
|---|---|---|
| `past_end` | read: the input ends before the field does | `third_party/serialize.py/conformance/float.txt` line 165 (`expect refused past_end`) |
| `nonzero_padding` | read: a nonzero unused bit in the final byte of a compressed field | `third_party/serialize.py/conformance/end.txt` lines 13-14 |
| `trailing_data` | read: a whole byte or more left after the packet | `third_party/serialize.py/conformance/end.txt` line 11 |
| `value_out_of_range` | read: a compressed integer above steps | `third_party/serialize.py/conformance/compressed_float.txt` line 110 (`expect refused value_out_of_range`) |
| `invalid_value` | write: a compressed value that is NaN, infinite or outside [min, max] (`p04_quantize`), or a step above steps (`p04_encode_compressed`) | docs/SPEC.md §5.1 line 2645 (row 10's write-side name; this contract's choice for this case) |
| `non_finite_float` | read and write: a float32/float64 pattern whose exponent is all ones; read: a compressed decode whose float32 value is not finite | `third_party/serialize.py/conformance/float.txt` lines 10 and 122, `double.txt`, `compressed_float.txt` (`compressed-float-refuse-decode-rounding-to-infinity`) |

The foundation's `M.BitReader` (runtime.go) refuses with its own message strings (`"exhausted"`, `"nonzero padding"`, `"trailing bytes"`, `"nonzero tail padding"`), raised as a Lua error whose value is `{ class = M.Refused, reason = ... }` (`M.refuse(reason)`; `M.invalid(reason)` raises `{ class = M.InvalidValue, reason = ... }` for a write, runtime.go lines 83-88). A test that reads over `M.BitReader` asserts that a refusal happened (`pcall` fails with `class == M.Refused`); the public functions below must return the tokens above, not those messages.

## TRIAL DRIVER CONTRACT (PUBLIC LUA CALL SURFACE).
- The referee copies `internal/codegen/lua2/runtime/slot_p04-floats-compressed.lua` alone into an empty directory. It loads the file with `loadfile(path, "t", env)` under `lua-5.4.8`, where `env` falls back to `_G`, runs the chunk, and calls the six functions below. Define them as global chunk functions (`function p04_decode_float32(...)`, not `local`); no other file is present. A Lua error raised by any of them fails the case. `raw` is a binary Lua string; `hex` results are lowercase.
  - `p04_decode_float32(raw)` returns `"ok", bits` (the 32-bit pattern as a non-negative integer) or `"past_end"` when `#raw < 4`, `"trailing_data"` when `#raw > 4`, or `"non_finite_float"`. `p04_decode_float64(raw)` likewise with 8 bytes and the 64-bit pattern (a negative Lua integer when the sign bit is set).
  - `p04_encode_float32(bits)` returns `"ok", hex, 32` (the four little-endian bytes) or `"non_finite_float"`; `p04_encode_float64(bits)` returns `"ok", hex, 64` or `"non_finite_float"`.
  - `p04_decode_compressed(min, max, res, raw)` (`min`, `max`, `res` are Lua floats, the declaration's decimals through `tonumber`; round each to float32 first) returns `"ok", step, wire_bits`, or `"past_end"` when `#raw < ceil(wire_bits / 8)`, `"trailing_data"` when `#raw > ceil(wire_bits / 8)`, `"nonzero_padding"` when an unused high bit of the final byte is set, or `"value_out_of_range"` when the step is above steps, or `"non_finite_float"` when the decoded value is not finite in float32.
  - `p04_encode_compressed(min, max, res, step)` (`step` a non-negative integer) returns `"ok", hex, wire_bits` (`ceil(wire_bits / 8)` bytes, unused high bits zero) or `"invalid_value"` when `step > steps`. (PACKET-WIRE §2.5 clamps a quantized integer to steps, so a quantizer never produces a step above steps; this encode takes a step index directly, and the contract refuses one above steps rather than clamping it.)
- Also define, for your tests (the referee does not call them): `p04_quantize(min, max, res, value)` returning `"ok", step` or `"invalid_value"` (NaN, an infinity, or outside [min, max]), and `p04_dequantize(min, max, res, step)` returning `"ok", f32_bits` or `"non_finite_float"`.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`p04_decode_compressed` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Technical description only. Floats and the compressed float: bare floats ride their finite IEEE-754 bits (NaN/infinity refused as non_finite_float), and the compressed float quantizes under the float32 two-rounding rule with no fused multiply-add, refusing an integer above steps on read.

## REPORT

List the edited files in PATHS, the DONE-WHEN output and exit status, and confirm the foundation suite (`-skip TestSlot_`) is still green.
