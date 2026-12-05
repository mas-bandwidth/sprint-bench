---
language: odin
feature: ranged integers
slot: p03-ranged-int
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: bafd2e2fb6a2674a3422097353b5c9f311c371dd88c0cbe249a0a3a239402b96
canary: sprint-cards-0ba522b7-61db-4e67-82bc-e62175331641
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_p03-ranged-int.go, internal/codegen/odin/runtime/slot_p03-ranged-int.odin, internal/codegen/odin/slot_p03-ranged-int_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P03RangedInt(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P03RangedInt(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=p03-ranged-int surface=packet wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Read `docs/PORT-ODIN.md` and `docs/PORTING.md` first. Foundation is landed at base: `internal/codegen/odin/runtime/packet.odin` (package `schema_runtime`) is the packet codec (`Write_Stream`, `write_stream_init`, `flush_writer`, `bytes_written`, `Read_Stream` (a plain struct: `data`, `num_bytes`, `bits_read`, `failed`), `bits_required`, `put_groups32`/`get_groups32`, `put_ranged`/`get_ranged`, `stream_end`, `Packet_Error`), and `internal/codegen/odin/run.go` has the test helper `Run(t, dir, args...)`, which runs `odin test <args...>` in `dir` with a 60 s timeout. Edit ONLY the three files in PATHS; touch NO shared files (`packet.odin`, `packet_test.odin`, `root.odin`, `odin.go`, `run.go`, `compiler/`).

THIS CARD IS THE RUNTIME. At this base the Odin target generates no codec: `odin.go`'s `Generate` is the packet skeleton, the compiler target exists only under `-tags schema_leg_odin`, and that target refuses every construct not in `compiler/carries_odin.go` (empty) before it reaches the emitter, so nothing calls `emitRangedInt`. The card's code is the runtime slot; the Go side is the test and a hook that stays callable.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. A refused read reports `Refusal.Wire`; an out-of-contract value reports `Refusal.Range` (the `Refusal :: enum { None, Wire, Range }` the stub declares). Zero panics (do span and offset arithmetic in unsigned `u128`), zero network, `t.TempDir()` + `t.Parallel()` in the Go test, no real time.

THE TASK (p03-ranged-int: ranged int).
- Spec: docs/SPEC.md §4.3 and §4.6; docs/PACKET-WIRE-ALGORITHM.md §2.1 bits_required, §2.4 PUT_RANGED, §1.4 PUT_GROUPS32/GET_GROUPS32, §3.2 GET_RANGED, §3 END (the packet end).
- bits_required = 0 iff min == max, else bitlen(max - min) in the unsigned domain.
- Write offset = unsigned(value) - unsigned(min) via PUT_GROUPS32, low 32-bit group first, LSB-first.
- Read refuses iff offset > unsigned(max) - unsigned(min); reject, never clamp.
- Unsigned domain end to end (ranges crossing zero, spans above 2^31 and above 2^63). Degenerate range: zero bits, and a read on an already failed stream still refuses.

FILES AND EXACT SURFACE.
1. `internal/codegen/odin/runtime/slot_p03-ranged-int.odin` (package `schema_runtime`) — keep `Refusal :: enum { None, Wire, Range }` and the three pre-wired signatures exactly, and implement:
   - `read_ranged :: proc(r: ^Read_Stream, min, max: i128) -> (value: i128, refusal: Refusal)` — read one ranged field at the cursor (no packet end), refusing (`.Wire`) on an exhausted or failed stream and on offset > span.
   - `write_ranged :: proc(w: ^Write_Stream, min, max, value: i128) -> Refusal` — write one ranged field, refusing (`.Range`) `value < min` or `value > max` before writing anything.
   - `decode_p03 :: proc(min, max: i128, bytes: []u8) -> (integer: i128, bits: int, refusal: Refusal)` — one field as a whole packet: `read_ranged`, then `stream_end`. `len(bytes)` must equal `(bits + 7) / 8` exactly and the high padding bits of the last byte must be zero; for `min == max`, `bits = 0` and only empty `bytes` is accepted. Any refusal is `.Wire`.
   - `encode_p03 :: proc(min, max, value: i128, out: []u8) -> (length: int, bits: int, refusal: Refusal)` — one field as a whole packet into `out`; `length = (bits + 7) / 8`, unused high bits zero; `.Range` on a value outside `[min, max]` or when `out` is too small (`len(out) < length`; a singleton needs no room, so an empty `out` is enough for it). `write_stream_init` needs a buffer whose length is a multiple of 8: use a local scratch array and copy `length` bytes into `out`.
   - Leave `run_p03 :: proc() -> Packet_Error` returning `.Refused`; the referee never calls it for this slot.
2. `internal/codegen/odin/slot_p03-ranged-int.go` — `emitRangedInt(u *ir.Unit) error`: return nil for a non-nil unit (the runtime carries the construct) and an error for a nil unit. Your test calls it.
3. `internal/codegen/odin/slot_p03-ranged-int_test.go` — replace both failing tests. Each test copies `runtime/packet.odin` and `runtime/slot_p03-ranged-int.odin` into `t.TempDir()`, writes an Odin test file there in package `schema_runtime` (`import "core:testing"`, `@(test)` procedures), and runs it with `Run(t, dir, ".")`. Read fixtures from the repository in Go (paths relative to the package directory, e.g. `../../../testdata/wire/bench_ints.bin`) and embed the bytes into the generated Odin source; keep expected values separate from the implementation. Make the Odin tests fail the run on a mismatch (`testing.expect` / `testing.expectf`).

VECTORS FOR `TestSlot_Odin_P03RangedInt`.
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

- Decode it with ten `read_ranged` calls and then `stream_end`; the values must be exactly f0=-37, f1=12345, f2=987654, f3=2, f4=-15, f5=777, f6=-2048, f7=200, f8=-543210, f9=99, and `bits_read` must equal the `.bits` value. Write the same values with ten `write_ranged` calls; the bytes must equal the golden exactly. Assert each field value, not only the bytes.
- Single-field round trips through `encode_p03` then `decode_p03` (assert bytes, bits and value) for at least: a shifted signed range, a range crossing zero with a span above 2^31, a full 64-bit span (`[-2^63, 2^63 - 1]`), and a singleton `min == max` (zero bits, empty bytes). Your own values; nothing here needs another slot.
- Refusals: an all-ones offset above the span (`decode_p03` gives `.Wire`); a truncated packet; a trailing byte; nonzero padding bits; a non-empty packet for a singleton; `encode_p03` of `min - 1` and `max + 1` (`.Range`).

NEGATIVE CONTROL (`TestSlot_Odin_P03RangedIntNegativeControl`). In a `t.TempDir()` copy of the bench_ints golden, set byte 0 to `0xFF` (field f0's offset becomes 255, above its span 200). Decoding the copy with the ten `read_ranged` calls must refuse at f0; the test fails if it decodes.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- The referee copies `internal/codegen/odin/runtime/*.odin` into a `runtime/` directory beside its own `main/main.odin` (`import rt "../runtime"`), builds it with `odin build main`, and runs one case per process. Bounds and values are decimal int64 strings parsed to `i128`. Every runtime file must therefore compile in that build. A case has one of two forms.
- One field as a whole packet: it calls `rt.decode_p03(min, max, bytes)` or `rt.encode_p03(min, max, value, out)`. `out` is 64 bytes long unless the case names a capacity, and then `len(out)` is exactly that capacity (it may be 0, or one byte short of `length`). It prints `{"ok":true,"value":{"integer":"<dec>","bits":<bits>}}` for a decode and `{"ok":true,"value":{"bytes":"<lowercase hex of out[:length]>","bits":<bits>}}` for an encode, `{"ok":false,"reason":"wire"}` when `decode_p03` returns `.Wire` and `{"ok":false,"reason":"range"}` when `encode_p03` returns `.Range`.
- Two fields in one packet, a lead field and then the field, each with its own range (either may be a singleton). Decode: the driver makes a `Read_Stream` over the packet bytes, calls `rt.read_ranged` for the lead and then for the field, takes `bits_read` as the bit count and calls `stream_end`; it prints `{"ok":true,"value":{"lead":"<dec>","integer":"<dec>","bits":<bits>}}`, or `{"ok":false,"reason":"wire"}` when a read returns `.Wire` or the packet end refuses. When the lead read refuses, the driver sets `failed` on the stream and still makes the second call, which must refuse too whatever its range. Encode: the driver calls `write_stream_init` on a 64-byte buffer, `rt.write_ranged` for the lead and then for the field, then `flush_writer`; it prints the first `bytes_written` bytes and `bits_written` in the encode form above, or `{"ok":false,"reason":"range"}` when a write returns `.Range`. A refused write must leave `bits_written` unchanged. In this form the reason is the refusal the procedure itself returned (`wire` for `.Wire`, `range` for `.Range`), so a read that returns `.Range` or a write that returns `.Wire` fails the case.
- Any other reply, a panic or a non-zero exit fails the case.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
