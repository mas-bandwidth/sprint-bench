---
language: lua2
feature: integer bits
slot: p02-int-bits
base: e44817ab4e08228cb2e42533e71db74a309d5bb7
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: aac7d53718670b408e1cbe6dd769ad4bd3cd45691a6e04f6eae0a7e8d3d18279
canary: sprint-cards-ca1ec060-425a-49e0-be0e-144b3555cda1
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e44817ab4e08228cb2e42533e71db74a309d5bb7
PATHS: internal/codegen/lua2/slot_p02-int-bits.go, internal/codegen/lua2/runtime/slot_p02-int-bits.lua, internal/codegen/lua2/slot_p02-int-bits_test.go, compiler/carries_lua2_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P02IntBits(|NegativeControl)$" ./internal/codegen/lua2/
DONE-WHEN: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P02IntBits(|NegativeControl)$" ./internal/codegen/lua2/
TAGS: lang=lua2 slot=p02-int-bits surface=packet wave=secondary base_sha=e44817ab4e08228cb2e42533e71db74a309d5bb7

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above. The `lua2` target is the clean-room Lua 5.4 target of the schema compiler, gated behind the build tag `schema_leg_lua2` in package `internal/codegen/lua2` (docs/PORT-LUA2.md). The foundation carries `bool` and bare `int8..int64`/`uint8..uint64` on the packet wire and the Form-1 and fixed table frames; every slot is pre-wired as a stub. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/lua2/slot_p02-int-bits.go` only calls `registerSlot("p02-int-bits")`. `Generate` (in the shared `internal/codegen/lua2/lua2.go`, outside PATHS) refuses a `bits(N)` field in `classifyScalar` ("uses an unported construct"), and a slot hook cannot change that. This card therefore does not reach `Generate` for `bits(N)`: keep the registration, and change the Go file only if your test needs an unexported helper there. (Bare `uint8..uint64`/`int8..int64` packet fields are already emitted by the foundation; `emitPacket` masks a signed value to its width before `putValue`.)
- `internal/codegen/lua2/runtime/slot_p02-int-bits.lua` is a three-line comment stub. It is used in two ways, and must work in both:
  1. `buildRuntime()` (`internal/codegen/lua2/runtime.go`) splices every `runtime/*.lua` file, in file-name order, verbatim into the generated `schema_lua2_runtime.lua`, just before that module's final `return M`, all in the one chunk of that module. There `M` is the runtime module table, and `M.refuse(reason)`, `M.invalid(reason)`, `M.BitWriter` and `M.BitReader` are in scope (see `runtimeLua` in runtime.go): `w:putValue(v, n)` and `r:getValue(n)` (n in 1..64, low 32 bits first), `r.bits_read`, `w.bits_written`, `w:flush()`, `w:bytes()` and `r:finish()`. A global function the slot file defines becomes a global of the Lua state that `require`s the runtime.
  2. The trial driver loads the same file on its own (see the contract below), where none of those runtime locals exist.
  So the file must be self-contained at top level: it may use runtime helpers only inside `if M ~= nil then ... end`, and it must not break the spliced runtime. Use `p02_`-prefixed names for everything it defines at top level (other slots' files share that chunk and that global namespace; a solved p03 file defines the globals `encode`/`decode`; at this base it is still a comment stub). The foundation suite (`go test -tags schema_leg_lua2 -skip TestSlot_ ./internal/codegen/lua2/`) must stay green.
- `compiler/carries_lua2_p02-int-bits.go` stays as it is. No carry key in `compiler/carries.go` names a packet integer or `bits(N)` construct.
- `internal/codegen/lua2/foundation_test.go` (same package and build tag) already provides `lua2run(t, dir)` (runs `lua driver.lua` in `dir` and fails the test on any Lua error), `repoPath(t, rel)`, `readHexFile(t, rel)` (lowercase hex of a repository file) and `readBitsFile(t, rel)`. `runtimeStubs` (runtime.go) embeds `runtime/*.lua`. In Lua, `rt.hex(s)` and `rt.toHex(b)` convert between hex and byte strings.

## THE STANDARD

- docs/SPEC.md §4.3; docs/PACKET-WIRE-ALGORITHM.md §1.1 (PUT_BITS/GET_BITS), §1.4 (PUT_VALUE/GET_VALUE, groups wider than 32), §2.4 (WRITE_SCALAR: `bits(N)` and bare `intN`/`uintN`), §3.3 (READ_SCALAR).
- `bits(N)` and bare `uintN` are `PUT_VALUE(value, N)`, N in [1,64]: the low N bits, LSB-first in declaration order; a group wider than 32 bits goes low 32 bits first, then the high N-32 bits. Every N-bit pattern is legal on read.
- A write value must fit its declared width (SPEC §5.1 row 11; Lua refuses in every build): for N < 64 the value must be in [0, 2^N-1]; a 64-bit field holds any 64-bit pattern.
- Read: a packet of fields is exactly `ceil(total_bits / 8)` bytes; reading past the end (exhaustion mid-field), a trailing byte, or a nonzero unused high bit in the final byte refuses. Reject, never clamp or truncate.
- Lua integers are 64-bit two's complement: an unsigned 64-bit value at or above 2^63 is a negative Lua integer with the same bits (compare unsigned with `math.ult`; `>>` is a logical shift).
- Do not hardcode fixture bytes in the runtime or the test: read every golden from its corpus file at test time.

## THE TASK

Corpus (all present at BASE):

- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the `ProbeBits` type of `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, `sensor uint32 | min = 0, max = 4294967295`, `nonce uint64 | min = 0, max = 18446744073709551615`. The two full-range ranged fields cost exactly 32 and 64 bits, so on the wire this is fields of widths 9, 33, 64, 32, 64. Decoded: small=511, boundary=8589934591, wide=18364758544493064720, sensor=4294967295, nonce=18446744073709551615 (wide and nonce are negative Lua integers with those bits).
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema). Decoded: b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164.

Tests, in `internal/codegen/lua2/slot_p02-int-bits_test.go` (each writes three files into `t.TempDir()` and then calls `lua2run`: the one file `Generate(&ir.Unit{Package: "p02"})` returns, the runtime, under its map key `schema_lua2_runtime.lua`; the slot file, read from `repoPath(t, "internal/codegen/lua2/runtime/slot_p02-int-bits.lua")` and written as `slot_p02-int-bits.lua`; and a `driver.lua` the test writes itself; the driver sets `package.path = "./?.lua;" .. package.path`, `require`s `schema_lua2_runtime`, and loads the slot file on its own with `loadfile(path, "t", env)` exactly as the referee does):

- `TestSlot_Lua2_P02IntBits`:
  - Decode `probebits.bin` and `bench_bits.bin` with `p02_decode` (below) and assert every field value above, then `p02_encode` the values and require the file's bytes (lowercase hex) and its `.bits` count.
  - Refusals: `probebits.bin` without its last byte (exhaustion), with one extra `00` byte (trailing byte), and with its final byte's unused bit 2 set (`| 0x04`: nonzero padding) decode to `"past_end"`, `"trailing_data"` and `"nonzero_padding"` respectively; `p02_encode` of 512 in a 9-bit field, of 4294967296 in a 32-bit field and of -1 in a 33-bit field each return `"invalid_value"`.
- `TestSlot_Lua2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, and require `p02_decode` of the copy (widths 9, 33, 64, 32, 64) to refuse with `"past_end"`. Removing the exhaustion/length check must turn this test red.

## REFUSAL TOKENS

Every refusal this card's public functions return is a lowercase string. The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`, cited below; verify with `grep -nw` at BASE); docs/PACKET-WIRE-ALGORITHM.md says only REFUSE and docs/SPEC.md §5.1 rows 2, 4 and 8 say only "refused". SPEC §5.1 row 10's recommended read-side `out_of_range` is not what the referee accepts. For a write, this card's contract uses `invalid_value`, SPEC §5.1 row 10's write-side name for an off-range compressed or ranged float (docs/SPEC.md line 2645), for a value that does not fit its declared width; the spec does not itself name a reason for a `bits(N)`/`uintN` width violation.

| token | when | where at BASE |
|---|---|---|
| `past_end` | read: the input ends before the packet does (exhaustion) | `third_party/serialize.py/conformance/bits.txt` line 154 (`expect refused past_end`) |
| `nonzero_padding` | read: a nonzero unused bit in the final byte | `third_party/serialize.py/conformance/end.txt` lines 13-14 |
| `trailing_data` | read: a whole byte or more left after the packet | `third_party/serialize.py/conformance/end.txt` line 11 |
| `invalid_value` | write: a value that does not fit its declared width | docs/SPEC.md §5.1 line 2645 (row 10's write-side name; this contract's choice for this case) |

The foundation's `M.BitReader` (runtime.go) refuses with its own message strings (`"exhausted"`, `"nonzero padding"`, `"trailing bytes"`, `"nonzero tail padding"`), raised as a Lua error whose value is `{ class = M.Refused, reason = ... }` (`M.refuse(reason)`; `M.invalid(reason)` raises `{ class = M.InvalidValue, reason = ... }` for a write, runtime.go lines 83-88). A test that reads over `M.BitReader` asserts that a refusal happened (`pcall` fails with `class == M.Refused`); the public functions below must return the tokens above, not those messages.

## TRIAL DRIVER CONTRACT (PUBLIC LUA CALL SURFACE).
- The referee copies `internal/codegen/lua2/runtime/slot_p02-int-bits.lua` alone into an empty directory. It loads the file with `loadfile(path, "t", env)` under `lua-5.4.8`, where `env` falls back to `_G`, runs the chunk, and calls `env.p02_decode` and `env.p02_encode`. Define them as global chunk functions (`function p02_decode(...)`, not `local`); no other file is present. A Lua error raised by either function fails the case.
  - `p02_decode(widths, raw)`: `widths` is a Lua array of field widths (integers in 1..64, declaration order), `raw` a binary Lua string. Returns `"ok", values` where `values` is a Lua array of integers, one per field (the field's unsigned bits; a 64-bit value at or above 2^63 is the negative Lua integer with those bits), or `"past_end"` when `#raw < ceil(sum(widths) / 8)`, `"trailing_data"` when `#raw > ceil(sum(widths) / 8)`, `"nonzero_padding"` when any unused high bit of the final byte is set.
  - `p02_encode(widths, values)`: `values` is a Lua array of integers, one per field. Returns `"ok", lowercase_hex_str, bits_int` (`bits_int` = sum of the widths; the hex is `ceil(bits / 8)` bytes, unused high bits zero), or `"invalid_value"` when a value does not fit its width (for a width below 64: below 0 or above 2^width - 1).

## PUBLIC TEXT

Technical description only. Integer bits: `bits(N)` and bare `uintN` as N raw bits via PUT_VALUE, low 32-bit group first, with exact packet length and zero padding on read and the declared width enforced on write.

## REPORT

List the edited files in PATHS, the DONE-WHEN output and exit status, and confirm the foundation suite (`-skip TestSlot_`) is still green.
