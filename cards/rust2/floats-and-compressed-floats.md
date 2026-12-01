---
language: rust2
feature: floats and compressed floats
slot: p04-floats-compressed
base: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-305779a0-d24d-405e-ab48-cbf33a6c04cf
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 1b6f9ddd667ab15fa2893955b385b3b92713c33a
PATHS: internal/codegen/rust2/slot_p04-floats-compressed.go, internal/codegen/rust2/runtime/slot_p04-floats-compressed.rs, internal/codegen/rust2/slot_p04-floats-compressed_test.go, compiler/carries_rust2_p04-floats-compressed.go
NEEDS: none
TEST: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/rust2/
DONE-WHEN: go test -tags schema_leg_rust2 -v -count=1 -run "^TestSlot_Rust2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/rust2/
TAGS: lang=rust2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=1b6f9ddd667ab15fa2893955b385b3b92713c33a

# p04-floats-compressed — Floats and compressed floats

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 1b6f9ddd667ab15fa2893955b385b3b92713c33a. `rust2` is the secondary, spec-only Rust backend (`docs/PORT-RUST2.md`), registered behind `//go:build schema_leg_rust2` in package `internal/codegen/rust2`, with its generator in `compiler/target_rust2.go`. What each file in PATHS is at this base:

- `internal/codegen/rust2/slot_p04-floats-compressed.go` defines `func slotP04FloatsCompressed(_ *ir.Unit) (map[string][]byte, error)` returning `slotUnimplemented("p04-floats-compressed")`. It is wired in the `slotHooks` map in `slots.go`. `Generate` in `rust2.go` (a shared file, outside PATHS) is an emitter skeleton: it writes only the package and protocol constants and calls no slot hook. So nothing this hook returns reaches emitted code, and this card does not change `Generate`. Make the hook return `nil, nil`; nothing else in this file is required.
- `internal/codegen/rust2/runtime/slot_p04-floats-compressed.rs` holds only `pub const SLOT: &str = "p04-floats-compressed";`. Keep that constant: `TestFoundationOracle` (`foundation_test.go`) mod-includes all 36 runtime slot files with `#[path = "slot_<slot>.rs"] mod slot_<slot_with_underscores>;` and asserts each `SLOT`. Each slot file is its own Rust module, so its names never clash with another slot's. This file is the slot's executable surface: the trial driver and your test both compile it. It must be self-contained (`std` only): the trial driver compiles it alone, without `runtime.rs`, so it cannot `use` the shared runtime's `BitWriter`/`BitReader`; write its own.
- `internal/codegen/rust2/slot_p04-floats-compressed_test.go` holds `TestSlot_Rust2_P04FloatsCompressed` and `TestSlot_Rust2_P04FloatsCompressedNegativeControl`, both `t.Fatalf` at base.
- `compiler/carries_rust2_p04-floats-compressed.go` is a `//go:build schema_leg_rust2` `package compiler` file holding only a comment. Floats are not a compiler carry construct, so leave it as it is.

## THE STANDARD

Read `docs/PORT-RUST2.md`, docs/SPEC.md §4.3, and docs/PACKET-WIRE-ALGORITHM.md §0 (bit order), §1.1, §1.4 (64-bit quantities low 32 bits first), §2.1 (`bits_required`), §2.4 (`float32`/`float64` rows), §2.5 (compressed float write), §3 (the `END` procedure), §3.4 (compressed float read) and §6.

- `float32` is the 32-bit IEEE-754 pattern, `float64` the 64-bit pattern, LSB-first, so on an aligned stream the bytes are the pattern in little-endian order. Every finite pattern is kept bit for bit: `-0` and subnormals are never flushed or re-signed. A pattern whose exponent field is all ones (a NaN with any payload or sign, or either infinity) is refused as `non_finite_float`: on read by testing the raw bits, on write before anything is emitted.
- Compressed `float32 | min, max, resolution`, all arithmetic in `f32` (Rust never fuses `a * b + c` into an FMA unless you call `mul_add`; do not call it): `delta = max - min`; `values = delta / res`, clamped to `[1, 4294967040]`; `steps = ceil(values)` as `u32`; `wire_bits = bits_required(0, steps)` = `32 - steps.leading_zeros()`. This standalone runtime takes the triple as given and applies the `[1, 4294967040]` clamp as a runtime fold, as `third_party/serialize.py/conformance/compressed_float.txt` pins (its header and the `bits-clamped` records); SPEC §4.6 and docs/PACKET-WIRE-ALGORITHM.md §2.5 make a triple that needs the clamp a compile error, but that refusal is the compiler's, not this card's.
- Write a value: check it is finite and in `[min, max]` first (refuse otherwise, never clamp the value); `normalized = (value - min) / delta`; `scaled = normalized * steps as f32` (an `f32` product); `integer = floor(scaled + 0.5)`; if `integer > steps` then `integer = steps` (the quantization clamp, needed once `steps >= 2^23`); `PUT_BITS(integer, wire_bits)`.
- Read: `integer = GET_BITS(wire_bits)`; `integer > steps` refuses; `value = (integer as f32 / steps as f32) * delta + min`, each step an `f32` rounding.
- After the last field, `END` refuses a whole unread byte and nonzero unused bits in the final byte.
- Refusal names: docs/PACKET-WIRE-ALGORITHM.md and docs/SPEC.md §5.1 say only REFUSE / "refused" for these cases; the referee scores the conformance corpus's tokens, spelled in `third_party/serialize.py/conformance/*.txt`: `past_end` (a read past the end of the data; `third_party/serialize.py/conformance/bits.txt:154`), `nonzero_padding` (a set bit among the final byte's unused bits; `third_party/serialize.py/conformance/end.txt:66`) and `trailing_data` (a whole byte or more left after the object; `third_party/serialize.py/conformance/end.txt:39`); `non_finite_float` (`third_party/serialize.py/conformance/float.txt:122`); and, on read, a compressed integer above `steps` is `value_out_of_range` (`third_party/serialize.py/conformance/compressed_float.txt:110`). SPEC §5.1 row 10's recommended read-side `out_of_range` is not what the referee accepts. On write, this card uses `invalid_value`, SPEC §5.1 row 10's write-side name, for a step above `steps` and for an unusable declaration (see the trial contract).

Never hardcode fixture bytes: the test reads them from `testdata/`.

## THE TASK

1. Runtime: `internal/codegen/rust2/runtime/slot_p04-floats-compressed.rs`, `std` only. Besides `SLOT`, `Reason` and the six trial functions below, give it a small LSB-first bit writer and reader and compressed-float helpers that quantize an `f32` value to its step and dequantize a step back to an `f32` value (your own `pub` names), so the test can stream several fields through one buffer. Under `rustc --edition=2021` (1.98.1) an unused item is only a warning. The module must still compile both standalone (the trial driver) and beside the other 35 stubs (the foundation oracle). The test build has no `-O`, so integer overflow and a shift by 64 or more panic there.
2. Test: `internal/codegen/rust2/slot_p04-floats-compressed_test.go`. Use the package's `rust2run(t, dir, entry, sources)` from `foundation_test.go`. It writes `runtime.rs`, all 36 runtime slot files (from the embedded `runtime/*.rs`, so your edited slot file is the one compiled) and your `sources` into `dir`, compiles `entry` with `rustc --edition=2021 --test`, and runs the test binary with a 60-second timeout. Your entry includes the slot with `#[path = "slot_p04-floats-compressed.rs"] mod slot;` and holds `#[test]` functions. Copy the fixture files you use (`compressed_probe.bin` and `compressed_probe.bits`) into `dir` (`repoRoot(t)` gives the repository root) and load them with `include_bytes!`/`include_str!`, as `TestFoundationOracle` does. Keep `t.Parallel()`, and use no network. `rust2run` calls `t.Skipf` when `rustc` is not on `PATH`; the gate has `rustc`, and a skip is not a pass: both tests must print `--- PASS`.

Positive vectors:
- `testdata/wire/compressed_probe.bin` (3 bytes; `testdata/wire/compressed_probe.bits` holds `24`) is the golden of `CompressedProbe` in `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (steps 1000, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (steps 10000, 14 bits). Read field by field it gives integers 1 and 142, which dequantize to the `f32` patterns `0x3c23d70b` and `0xc09b74bc`; check the 24-bit count against the `.bits` file and pass `END`. Quantizing those two values gives back 1 and 142, and writing them reproduces the 3 bytes. Assert the integers, the value bit patterns (`f32::to_bits`), the bit count and the bytes.
- Compressed helpers: quantizing `10.0` over `[0, 10]` at 0.01 gives 1000, `0.0` and `-0.0` give 0; over `[0, 8388609]` at resolution 1 (steps 8388609, 24 bits), quantizing `8388609.0` gives 8388609 (`scaled + 0.5` rounds to 8388610 in `f32` and the integer clamp brings it back).
- Single-field trial functions: `decode_compressed(0.0, 10.0, 0.01, &[0xe8, 0x03])` is `Ok((1000, 10))` and `encode_compressed(0.0, 10.0, 0.01, 1000)` is `Ok((vec![0xe8, 0x03], 10))`; `decode_compressed(-5.0, 5.0, 0.001, &[0x10, 0x27])` is `Ok((10000, 14))`.
- Raw floats, decode then encode back to the same bytes: float32 bytes `db 0f 49 40` are `0x40490fdb`; float32 bytes `ff ff 7f 00` are the largest subnormal `0x007fffff`; float64 bytes `00 00 00 00 00 00 00 80` are `-0`, `0x8000000000000000`; float64 bytes `55 55 55 55 55 55 d5 3f` are `0x3fd5555555555555`; float64 bytes `01 00 00 00 00 00 00 00` are the smallest subnormal `0x0000000000000001`. (`third_party/serialize.py/conformance/float.txt` and `double.txt` hold more such vectors; using them is optional.)

Refusals (the variant, then its spec token in the table below): `Reason::NonFiniteFloat` for float32 bytes `00 00 80 7f` (+Inf), float32 bytes `01 00 c0 ff` (a NaN), float64 bytes `00 00 00 00 00 00 f0 ff` (-Inf), `encode_float32(0x7f800000)` and `encode_float64(0xfff8000000000000)`. `Reason::PastEnd` for float32 with 3 bytes and float64 with 7 bytes. `Reason::TrailingData` for float32 with 5 bytes. `Reason::NonzeroPadding` for `decode_compressed(0.0, 10.0, 0.01, &[0xe8, 0x07])` (bit 2 of the final byte is an unused bit). `Reason::ValueOutOfRange` for `decode_compressed(0.0, 10.0, 0.01, &[0xe9, 0x03])` (integer 1001) and `decode_compressed(-5.0, 5.0, 0.001, &[0x11, 0x27])` (10001). `Reason::InvalidValue` for `encode_compressed(0.0, 10.0, 0.01, 1001)`. Your quantize helper returns an error (its own error type, not `Reason`, for example `Result<u32, ()>`) for `10.5`, `-0.001` and `f32::MAX` over `[0, 10]`, and for NaN and infinity.

NegativeControl: copy `compressed_probe.bin` into `t.TempDir()`, overwrite its `boundary` field (the low 10 bits: byte 0 and the low 2 bits of byte 1) with integer 1001 (the bytes become `e9 3b 02`; keep the upper six bits of byte 1), compile against that copy in its own `rust2run` call (its own `t.TempDir()` and entry, whose `#[test]` loads the copy with `include_bytes!` and asserts the refusal, so the Rust binary fails if the read accepts), and require the `boundary` read to refuse as `Reason::ValueOutOfRange`. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The spec makes Rust's write-side value checks debug assertions; this card's trial functions instead return `Err` for a broken write contract in every build, and never panic.
- The referee copies only `internal/codegen/rust2/runtime/slot_p04-floats-compressed.rs` next to its own `driver.rs`, which says `#[path = "slot_p04-floats-compressed.rs"] mod slot;` and calls the functions below. It builds with `rustc --edition 2021 -O -o driver driver.rs` (1.98.1, `std` only, no `runtime.rs`). The module must expose exactly:
  - `pub enum Reason { PastEnd, NonzeroPadding, TrailingData, NonFiniteFloat, ValueOutOfRange, InvalidValue }` (exactly these six variants: the driver matches them exhaustively; derives are up to you)
  - `pub fn decode_float32(raw: &[u8]) -> Result<u32, Reason>`
  - `pub fn encode_float32(bits: u32) -> Result<Vec<u8>, Reason>`
  - `pub fn decode_float64(raw: &[u8]) -> Result<u64, Reason>`
  - `pub fn encode_float64(bits: u64) -> Result<Vec<u8>, Reason>`
  - `pub fn decode_compressed(min: f32, max: f32, res: f32, raw: &[u8]) -> Result<(u32, u32), Reason>`
  - `pub fn encode_compressed(min: f32, max: f32, res: f32, step: u32) -> Result<(Vec<u8>, u32), Reason>`
- Each call is one packet holding one field. `decode_float32`/`decode_float64` read 32/64 bits (`Reason::PastEnd` if the data is shorter), refuse an all-ones exponent as `Reason::NonFiniteFloat`, then run `END` (`Reason::TrailingData` for any byte past the field), and return the raw IEEE-754 pattern. `encode_float32`/`encode_float64` refuse an all-ones exponent as `Reason::NonFiniteFloat` and otherwise return the 4/8 little-endian bytes.
- The compressed functions take the declaration as `f32` (the driver parses the decimal strings `"0"`, `"10"`, `"0.1"`, ... with `str::parse::<f32>()`) and work on the step integer, not on a float value. `decode_compressed` reads `wire_bits` bits (`Reason::PastEnd` if the data is shorter), refuses `integer > steps` as `Reason::ValueOutOfRange`, then runs `END` (`Reason::NonzeroPadding` for a set unused bit in the final byte, `Reason::TrailingData` for a whole byte left), and returns `Ok((integer, wire_bits))`. `encode_compressed` takes a step index directly, not a value: docs/PACKET-WIRE-ALGORITHM.md §2.5 clamps a quantizer's integer to `steps`, but a step above `steps` is never a quantizer output, so this contract refuses it as `Reason::InvalidValue` (the spec does not name this case) and returns `Ok((bytes, wire_bits))` with `(wire_bits + 7) / 8` bytes and zero padding bits. A declaration whose `delta` or `values` is not finite is `Reason::InvalidValue`. Never clamp.
- The driver reports each variant by its spec token:

  | variant | token |
  |---|---|
  | `Reason::PastEnd` | `past_end` |
  | `Reason::NonzeroPadding` | `nonzero_padding` |
  | `Reason::TrailingData` | `trailing_data` |
  | `Reason::NonFiniteFloat` | `non_finite_float` |
  | `Reason::ValueOutOfRange` | `value_out_of_range` (read side) |
  | `Reason::InvalidValue` | `invalid_value` (write side) |

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`decode_compressed` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are within the four in PATHS (the carry file may stay unchanged).
