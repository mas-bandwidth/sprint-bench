---
language: zig
feature: ranged integers
slot: p03-ranged-int
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-cc07def6-5ff2-459d-afd6-acaf68b6ebfa
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_p03-ranged-int.go, internal/codegen/zig/runtime/slot_p03-ranged-int.zig, internal/codegen/zig/slot_p03-ranged-int_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P03RangedInt(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P03RangedInt(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=p03-ranged-int surface=packet wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Read `docs/PORT-ZIG.md` and `docs/PORTING.md` first. Foundation is landed at base: `internal/codegen/zig/runtime/packet.zig` is the packet codec (`WriteStream`, `ReadStream`, `bitsRequired`, `putGroups32`/`getGroups32`, `putRanged`/`getRanged`, `ReadStream.end`), and `internal/codegen/zig/run.go` has the test helper `Run(t, dir, args...)`, which runs `zig test <args...>` in `dir` with a 60 s timeout. Edit ONLY the three files in PATHS; touch NO shared files (`packet.zig`, `root.zig`, `zig.go`, `run.go`, `compiler/`).

THIS CARD IS THE RUNTIME. At this base the Zig target generates no codec: `zig.go`'s `Generate` is the packet skeleton, the compiler target exists only under `-tags schema_leg_zig`, and that target refuses every construct not in `compiler/carries_zig.go` (empty) before it reaches the emitter, so nothing calls `emitRangedInt`. The card's code is the runtime slot; the Go side is the test and a hook that stays callable.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. A refused read reports `error.Wire`; an out-of-contract value reports `error.Range` (the error sets the stub declares). Zero panics (ReleaseSafe traps integer overflow, so do span and offset arithmetic in unsigned `u128` with wrapping subtraction), zero network, `t.TempDir()` + `t.Parallel()` in the Go test, no real time.

THE TASK (p03-ranged-int: ranged int).
- Spec: docs/SPEC.md §4.3 and §4.6; docs/PACKET-WIRE-ALGORITHM.md §2.1 bits_required, §2.4 PUT_RANGED, §1.4 PUT_GROUPS32/GET_GROUPS32, §3.2 GET_RANGED, §6 packet end.
- bits_required = 0 iff min == max, else bitlen(max - min) in the unsigned domain.
- Write offset = unsigned(value) - unsigned(min) via PUT_GROUPS32, low 32-bit group first, LSB-first.
- Read refuses iff offset > unsigned(max) - unsigned(min); reject, never clamp.
- Unsigned domain end to end (ranges crossing zero, spans above 2^31 and above 2^63). Degenerate range: zero bits, and a read on an already failed stream still refuses.

FILES AND EXACT SURFACE.
1. `internal/codegen/zig/runtime/slot_p03-ranged-int.zig` — keep `slot`, `DecodeOut` (`integer: i128, bits: u16`) and `EncodeOut` (`len: usize, bits: u16`) exactly as the stub declares them, and implement:
   - `pub fn readRanged(r: *packet.ReadStream, min: i128, max: i128) error{Wire}!i128` — read one ranged field at the cursor (no packet end), refusing on an exhausted or failed stream and on offset > span.
   - `pub fn writeRanged(w: *packet.WriteStream, min: i128, max: i128, value: i128) error{Range}!void` — write one ranged field, refusing `value < min` or `value > max` before writing anything.
   - `pub fn decode(min: i128, max: i128, bytes: []const u8) error{Wire}!DecodeOut` — one field as a whole packet: `readRanged`, then packet end. `bytes.len` must equal `ceil(bits/8)` exactly and the high padding bits of the last byte must be zero; for `min == max`, `bits = 0` and only empty `bytes` is accepted. `integer` is the decoded value, `bits` the logical bit count.
   - `pub fn encode(min: i128, max: i128, value: i128, out: []u8) error{Range}!EncodeOut` — one field as a whole packet into `out`; `len = ceil(bits/8)`, unused high bits zero; `error.Range` on a value outside `[min, max]` or when `out` is too small. `packet.WriteStream.init` needs a buffer whose length is a multiple of 8: use a local scratch buffer and copy `len` bytes into `out`.
   - Leave `pub fn run()` returning `error.UnimplementedSlot`: `root.zig`'s shared test "all 36 slots refuse at base" calls every slot's `run()` and expects that error, and the referee never calls `run()`.
2. `internal/codegen/zig/slot_p03-ranged-int.go` — `emitRangedInt(u *ir.Unit) error`: return nil for a non-nil unit (the runtime carries the construct) and an error for a nil unit. Your test calls it.
3. `internal/codegen/zig/slot_p03-ranged-int_test.go` — replace both failing tests. Each test copies `runtime/packet.zig` and `runtime/slot_p03-ranged-int.zig` into `t.TempDir()`, writes a Zig test file there that `@import`s the slot, and runs it with `Run(t, dir, "<file>.zig")`. Do not run `root.zig`. Read fixtures from the repository in Go (paths relative to the package directory, e.g. `../../../testdata/wire/bench_ints.bin`) and embed the bytes into the generated Zig source; keep expected values separate from the implementation.

VECTORS FOR `TestSlot_Zig_P03RangedInt`.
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

- Decode it with ten `readRanged` calls and then `ReadStream.end`; the values must be exactly f0=-37, f1=12345, f2=987654, f3=2, f4=-15, f5=777, f6=-2048, f7=200, f8=-543210, f9=99, and `bits_read` must equal the `.bits` value. Write the same values with ten `writeRanged` calls; the bytes must equal the golden exactly. Assert each field value, not only the bytes.
- Single-field round trips through `encode` then `decode` (assert bytes, bits and value) for at least: a shifted signed range, a range crossing zero with a span above 2^31, a full 64-bit span (`[-2^63, 2^63 - 1]`), and a singleton `min == max` (zero bits, empty bytes). Your own values; nothing here needs another slot.
- Refusals: an all-ones offset above the span (`decode` gives `error.Wire`); a truncated packet; a trailing byte; nonzero padding bits; a non-empty packet for a singleton; `encode` of `min - 1` and `max + 1` (`error.Range`).

NEGATIVE CONTROL (`TestSlot_Zig_P03RangedIntNegativeControl`). In a `t.TempDir()` copy of the bench_ints golden, set byte 0 to `0xFF` (field f0's offset becomes 255, above its span 200). Decoding the copy with the ten `readRanged` calls must refuse at f0; the test fails if it decodes.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- The referee copies `internal/codegen/zig/runtime/*.zig` beside its own `main.zig`, which does `@import("slot_p03-ranged-int.zig")`, builds it with `zig build-exe main.zig -lc -O ReleaseSafe`, and per case calls `decode(min, max, bytes)` or `encode(min, max, value, out)` with a 64-byte `out`. Bounds and values are decimal int64 strings parsed to `i128`.
- It prints `{"ok":true,"value":{"integer":"<dec>","bits":<bits>}}` for a decode and `{"ok":true,"value":{"bytes":"<lowercase hex of out[0..len]>","bits":<bits>}}` for an encode, `{"ok":false,"reason":"wire"}` for any `decode` error and `{"ok":false,"reason":"range"}` for any `encode` error. A panic or a non-zero exit fails the case.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
