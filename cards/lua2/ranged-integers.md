---
language: lua2
feature: ranged integers
slot: p03-ranged-int
base: e44817ab4e08228cb2e42533e71db74a309d5bb7
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 440efe6cdad495bc9f98572c3a4bb5edc1a713209d92ee36cc0f4a4be3cda58c
canary: sprint-cards-2cd88957-e612-40f5-9692-c0cb904018b3
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e44817ab4e08228cb2e42533e71db74a309d5bb7
PATHS: internal/codegen/lua2/slot_p03-ranged-int.go, internal/codegen/lua2/runtime/slot_p03-ranged-int.lua, internal/codegen/lua2/slot_p03-ranged-int_test.go, compiler/carries_lua2_p03-ranged-int.go
NEEDS: none
TEST: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P03RangedInt(|NegativeControl)$" ./internal/codegen/lua2/
DONE-WHEN: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P03RangedInt(|NegativeControl)$" ./internal/codegen/lua2/
TAGS: lang=lua2 slot=p03-ranged-int surface=packet wave=secondary base_sha=e44817ab4e08228cb2e42533e71db74a309d5bb7

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above. The `lua2` target is the clean-room Lua 5.4 target of the schema compiler, gated behind the build tag `schema_leg_lua2` in package `internal/codegen/lua2` (docs/PORT-LUA2.md). The foundation carries `bool` and bare `int8..int64`/`uint8..uint64` on the packet wire and the Form-1 and fixed table frames; every slot is pre-wired as a stub. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/lua2/slot_p03-ranged-int.go` only calls `registerSlot("p03-ranged-int")`. `Generate` (in the shared `internal/codegen/lua2/lua2.go`, outside PATHS) refuses every ranged field in `classifyScalar` ("ranged integer or timestamp — unported for this slot"), and a slot hook cannot change that. This card therefore does not reach `Generate`: keep the registration, and change the Go file only if your test needs an unexported helper there.
- `internal/codegen/lua2/runtime/slot_p03-ranged-int.lua` is used in two ways, and must work in both:
  1. `buildRuntime()` (`internal/codegen/lua2/runtime.go`) splices it verbatim into the generated `schema_lua2_runtime.lua`, just before that module's final `return M`. There `M` is the runtime module table, and `M.refuse(reason)`, `M.invalid(reason)`, `M.BitWriter` and `M.BitReader` are in scope (see `runtimeLua` in runtime.go). Use `w:putValue(v, n)` and `r:getValue(n)` (n in 1..64, low 32 bits first), `r.bits_read`, `w.bits_written`, `w:flush()`, `w:bytes()` and `r:finish()`.
  2. The trial driver loads the same file on its own (see the contract below), where none of those runtime locals exist.
  So the file must be self-contained at top level: it may define runtime helpers only inside `if M ~= nil then ... end`, and it must not break the spliced runtime. Inside that block define the two runtime helpers named in the contract below, `M.putRanged` and `M.getRanged`. The foundation suite (`go test -tags schema_leg_lua2 -skip TestSlot_ ./internal/codegen/lua2/`) must stay green.
- `compiler/carries_lua2_p03-ranged-int.go` stays as it is. No carry key in `compiler/carries.go` covers a packet ranged int (the only range key, `one-sided-range`, is a table rule).
- `internal/codegen/lua2/foundation_test.go` (same package and build tag) already provides `lua2run(t, dir)` (runs `lua driver.lua` in `dir` and fails the test on any Lua error), `repoPath(t, rel)`, `readHexFile(t, rel)` (lowercase hex of a repository file) and `readBitsFile(t, rel)`. `runtimeStubs` (runtime.go) embeds `runtime/*.lua`. In Lua, `rt.hex(s)` and `rt.toHex(b)` convert between hex and byte strings.

## THE STANDARD

- docs/SPEC.md §4.3; docs/PACKET-WIRE-ALGORITHM.md §2.1 (bits_required), §2.4 (PUT_RANGED), §3.2 (GET_RANGED).
- bits_required = 0 iff min==max, else bitlen(max-min) computed in the unsigned 64-bit domain.
- Write offset = unsigned(value) - unsigned(min), in bits_required bits, LSB-first (low 32-bit group first).
- Read refuses iff offset > unsigned(max) - unsigned(min). Reject, never clamp.
- Stay in the unsigned domain end to end: ranges crossing zero, spans above 2^31 and the full 64-bit span (Lua integers wrap; compare unsigned with `math.ult`). A degenerate range (min == max) costs zero bits and reads back min.
- Do not hardcode fixture bytes in the runtime or the test: read every golden from its corpus file at test time.

## THE TASK

Corpus and rules:

`testdata/wire/bench_ints.bin` (14 bytes; `testdata/wire/bench_ints.bits` holds `110`) is one packet of ten ranged `int32` fields, written in this order with these ranges (its schema file is not in this tree, and this card does not generate code from a schema: the vectors exercise the slot's runtime codec directly):

| field | min | max | bits | value in the golden |
|---|---|---|---|---|
| f0 | -100 | 100 | 8 | -37 |
| f1 | 0 | 65535 | 16 | 12345 |
| f2 | -1000000 | 1000000 | 21 | 987654 |
| f3 | 0 | 3 | 2 | 2 |
| f4 | -15 | 15 | 5 | -15 |
| f5 | 0 | 1000 | 10 | 777 |
| f6 | -2048 | 2047 | 12 | -2048 |
| f7 | 0 | 255 | 8 | 200 |
| f8 | -600000 | 600000 | 21 | -543210 |
| f9 | 0 | 100 | 7 | 99 |

Reading the golden field by field with those ranges (LSB-first, declaration order) must give exactly those ten values, consume 110 bits and pass the packet end (the last byte carries two zero padding bits); writing the ten values must reproduce the 14 bytes exactly. Assert every field value, the bit count and the bytes; a test that only copies bytes proves nothing. Read the `.bin` and `.bits` files from the repository at test time (the test may hand their bytes to the code under test); do not hard-code them in the implementation.

`examples/Types.schema` and `examples/Degenerate.schema` are not vectors for this card: they need constructs owned by slots that have not landed at this base, and `Degenerate.schema` declares no ranged field.

Tests, in `internal/codegen/lua2/slot_p03-ranged-int_test.go` (each writes the generated runtime from `Generate(&ir.Unit{Package: "p03"})`, the slot file and a `driver.lua` into `t.TempDir()`, then calls `lua2run`):

- `TestSlot_Lua2_P03RangedInt`:
  - Decode `testdata/wire/bench_ints.bin` field by field with `M.getRanged` over `M.BitReader`, and assert the ten values and that `bits_read` equals the `.bits` count. Write the values back with `M.putRanged` over `M.BitWriter` and require the same bytes and bit count.
  - Through the standalone `encode`/`decode` below, cover a shifted range, a range crossing zero with a span above 2^31, the full span `[math.mininteger, math.maxinteger]` and a singleton.
  - Refusals: an all-ones offset above the span (for example the byte `ff` for `[-100, 100]`), offsets 6 and 7 for `[0, 5]`, nonzero padding bits, a byte string that is too short or too long, `hi < lo`, and an encode value outside the range.
- `TestSlot_Lua2_P03RangedIntNegativeControl`: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (f0's offset becomes 255, above its span of 200), and require the read of that copy to refuse. Removing the offset check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC LUA CALL SURFACE).
- The referee uses `internal/codegen/lua2/runtime/slot_p03-ranged-int.lua` in both of the ways above, under `lua-5.4.8`.
- On its own: it loads the file with `loadfile(path, "t", env)`, where `env` falls back to `_G`, runs the chunk, and calls `env.encode` and `env.decode`. Define them as global chunk functions (`function encode(...)`, not `local`); no runtime module is present.
  - `encode(lo, hi, value)` (64-bit Lua integers) returns `"ok", lowercase_hex_str, bits_int` on success, or `"range"` when `hi < lo`, `value < lo` or `value > hi`.
  - `decode(lo, hi, raw)` (`raw` is a binary Lua string) returns `"ok", decoded_int, bits_int` on success, or `"wire"` when `hi < lo`, `#raw ~= (bits_required + 7) // 8` (so a singleton needs `raw == ""`), unused high bits of the final byte are set, or the unsigned offset is above the span. LSB-first, never clamped.
- Assembled: it splices the file into the base `runtimeLua` just before the final `return M`, as `buildRuntime()` does, loads the result as one chunk and calls these two functions of the returned module on packets of one or more ranged fields (other ranges and values than the corpus file):
  - `M.putRanged(w, lo, hi, value)` writes one field to the `M.BitWriter` `w` (nothing for a singleton). It calls `M.invalid(reason)` and writes nothing when `hi < lo`, `value < lo` or `value > hi`. The referee writes the fields in order, then reads `w.bits_written`, calls `w:flush()` and takes `w:bytes()`.
  - `M.getRanged(r, lo, hi)` reads one field from the `M.BitReader` `r` and returns its value as a Lua integer (`lo` for a singleton, reading nothing). It calls `M.refuse(reason)` when `hi < lo` or the unsigned offset is above the span. The referee reads the fields in order, reads `r.bits_read`, then calls `r:finish()`.
  Only errors raised through `M.refuse` and `M.invalid` count as refusals; any other error is a failure.

## PUBLIC TEXT

Technical description only. Ranged integers: offset = value - min in the unsigned domain, in bits_required bits, low group first; the reader refuses any offset above the span and never clamps.

## REPORT

List the edited files in PATHS, the DONE-WHEN output and exit status, and confirm the foundation suite (`-skip TestSlot_`) is still green.
