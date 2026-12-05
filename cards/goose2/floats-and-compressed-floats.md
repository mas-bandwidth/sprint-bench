---
language: goose2
revision: 2
feature: floats and compressed floats
slot: p04-floats-compressed
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-4324074a-358e-433a-9032-f1016a0876d2
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: ae2fa3f75549896f8891d2ce191ee5b3541816c28278add2fa5f847f32cdc354
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p04-floats-compressed.go, internal/codegen/goose2/runtime/slot_p04-floats-compressed.goose, internal/codegen/goose2/slot_p04-floats-compressed_test.go, compiler/carries_goose2_p04-floats-compressed.go
NEEDS: none
TEST: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P04FloatsCompressed(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p04-floats-compressed surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p04-floats-compressed.go` only calls `registerSlot("p04-floats-compressed")`. The shared emitter `goose2.go` (outside PATHS) refuses every float field ("not yet ported (bool and bare uint8..uint64 only)"). A slot hook cannot change that, so this card does not reach `Generate` for floats: it is the runtime arithmetic and its test. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p04-floats-compressed.goose` is a comment-only stub. It is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no `import` line, no use of any other runtime declaration (`BitReader`, `get_value`, ...), and names that cannot collide with the core or with other slot files (prefix every declaration with `p04_`).
- Core runtime (goose2::), usable from tests: `bit_reader(data)`, `get_value(r, n) -> u64` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read`, `reader_end(r) -> bool` (packet end: trailing byte or nonzero padding is false), `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `w.bits_written`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p04-floats-compressed.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`) and `mustContain(t, got, want)`. The slot test at base is `package goose2` with the `//go:build schema_leg_goose2` tag; keep the tag and change its package clause to `goose2_test` to use them. The test runs in the package directory, so `os.ReadFile("runtime/slot_p04-floats-compressed.goose")` reads the slot file.

Goose facts this card needs (`goose_spec.md` §3.1, §6.3, §12):

- `f32` arithmetic stays 32-bit, and storing a result in an `f32` `let`/`var` rounds it there; write each rounding step as its own `f32` binding. `x as! u64` of a float truncates toward zero. Any integer converts to a float implicitly.
- A float literal adapts to the `f32` parameter it is passed to (folded at full precision, rounded once to `f32`). Write every literal with a decimal point (`10.0`, `340282346638528859811704183484516925440.0`): an integer literal above `u64` range does not compile.
- There is no bit-cast operator. To see an `f32`'s bit pattern, push it into an `f32[>..]` and call `to_bytes(a)`: the image is the varint byte count (one byte, `4`) followed by the four little-endian bytes. `from_bytes<f32[>..]>(img)` (returns the array and a `bool`) turns such an image back into an `f32`.

## THE STANDARD

Work only from the specification, never from an existing port. The port plan is `docs/PORT-GOOSE2.md`. This slot is governed by `docs/SPEC.md` §4.3 and `docs/PACKET-WIRE-ALGORITHM.md` §2.4 (the `float32`/`float64` rows), §2.5 (compressed write) and §3.4 (compressed read).

- `float32`/`float64`: the raw IEEE-754 bit pattern, little-endian on the wire (float64 is low dword first, which for whole bytes is plain little-endian). `-0` and subnormals bit exact. A pattern whose exponent field is all ones (NaN of any payload or sign, either infinity) is refused as `non_finite_float` on read and on write. Read refuses a byte string shorter than 4 (8) bytes as `past_end` and a longer one as `trailing_data`.
- Compressed `float32 | min, max, resolution`, in float32 arithmetic: `delta = max - min`, `values = delta / res` clamped to `[1, 4294967040]`, `steps = ceil(values)` (an unsigned 32-bit integer), `wire_bits = bitlen(steps)` (bits_required(0, steps)). SPEC §4.6 and PACKET-WIRE §2.5 say a triple that is not finite in float32 or that needs the `[1, 4294967040]` clamp does not compile; that compile-time refusal is the compiler's, not this card's. This standalone runtime takes the triple as given and applies the clamp as a runtime fold, as the corpus pins (the `values-clamped` records of `compressed_float.txt`).
- Compressed read: the integer is `wire_bits` bits, LSB-first; `integer > steps` refuses as `value_out_of_range`. `value = ((integer / steps) * delta) + min`, every step rounded to float32 (never one fused multiply-add). A decode whose value is not finite refuses as `non_finite_float`.
- Compressed write: refuse a value that is NaN or infinite (`non_finite_float`) or finite but outside `[min, max]` (SPEC §5.1 row 10; this card's token is the corpus's `value_out_of_range`) BEFORE quantizing; then `normalized = (value - min) / delta`, `scaled = normalized * steps` rounded to float32, `integer = floor(scaled + 0.5)` (a second rounding), and `integer > steps` becomes `steps` (the quantization clamp only, never a value clamp).
- Never hardcode fixture bytes: the test reads the fixtures from the workspace.

Refusals: the referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` writes a bare REFUSE and `docs/SPEC.md` §5.1 says only "refused" for these rows, and SPEC §5.1 row 10's recommended `out_of_range` is not what the referee accepts. This card uses `value_out_of_range` for both directions. The slot functions return an `i64` status; each code is exactly one token (the driver prints `refuse <token>`):

| code | token | when | spelled at BASE |
|---|---|---|---|
| `0` | (none) | accepted | |
| `1` | `past_end` | the read needs bits past the end of the input (too short, truncated) | `third_party/serialize.py/conformance/float.txt:170`, `string.txt:151` |
| `2` | `nonzero_padding` | a nonzero padding bit (unused high bits of the final byte, or ALIGN padding) | `third_party/serialize.py/conformance/end.txt:14` (header) and its records, `align.txt:86` |
| `3` | `trailing_data` | a whole byte or more left after the object | `third_party/serialize.py/conformance/end.txt:11` (header), `end.txt:39` |
| `4` | `value_out_of_range` | READ: a compressed integer above `steps`; WRITE: a value outside `[min, max]`, or a step index above `steps` | `third_party/serialize.py/conformance/compressed_float.txt:110` |
| `5` | `non_finite_float` | a NaN or an infinity (all-ones exponent), on read and on write | `third_party/serialize.py/conformance/double.txt:106`, `compressed_float.txt:443` |

## THE TASK

Corpus:

- `third_party/serialize.py/conformance/float.txt` and `double.txt`: records separated by blank lines, `#` comment lines. Use every record whose `operation` is `float` (`double`); skip the two `operation sequence` records in `float.txt` (they need the bits and bool slots). `bytes` is the wire as uppercase hex pairs separated by spaces (empty after `bytes` for an empty stream). `expect bits = 0x...` is an accept with that bit pattern; `expect refused non_finite_float` is status `5`; `expect refused past_end` is status `1`. A record with the line `writer canonical` must also encode its bit pattern back to exactly its bytes.
- `third_party/serialize.py/conformance/compressed_float.txt`: 37 `operation compressed_float` records, each with `param min = M`, `param max = X`, `param res = R` (decimal strings), `bytes`, and `expect bits = 0x...` (accept: `consumed` is the wire width, and the decoded value has that float32 bit pattern), `expect refused value_out_of_range` (status `4`), `expect refused past_end` (status `1`) or `expect refused non_finite_float` (the integer is in range, the decoded value is not finite: status `5` from `p04_dequantize`). A record with `writer_input bits = 0x...` must also quantize that float32 input with the slot's own `p04_quantize` and write the resulting integer with `p04_compressed_encode`, giving exactly the record's bytes.
- `testdata/wire/compressed_probe.bin` (`testdata/wire/compressed_probe.bits` holds `24`) is the golden of `CompressedProbe` in `examples/Wire.schema`: `boundary float32 | min = 0, max = 10, resolution = 0.01` (1000 steps, 10 bits) then `offset float32 | min = -5, max = 5, resolution = 0.001` (10000 steps, 14 bits). Its integers are boundary `1` and offset `142`.

Tests, in `internal/codegen/goose2/slot_p04-floats-compressed_test.go`:

- `TestSlot_Goose2_P04FloatsCompressed`:
  - Compile the slot file alone exactly as the trial driver does: pass its text as `p04.goose` beside a `main.goose` that starts with `import .p04;` and does not import `goose2` (generate the Goose source from the corpus in Go; the `compressed_probe.bin` check below is a separate program that does import `goose2`), plus any fixture read with `embed_file`, and run it with `goose2run`. `goose2run` also writes `goose2.goose` into the directory, but a Goose program compiles only the files its root imports, so the slot file is compiled alone, as in the trial (an accidental use of a core name fails to compile). Also run `goose check p04.goose` on the slot file in an empty `t.TempDir()` with the binary `goose2run` uses (`GOOSE`, else `goose` on PATH, else `$GOOSE`) and require it to succeed.
  - Every float/double record above through `p04_float32_*` / `p04_float64_*`, and every compressed record through `p04_compressed_decode`, `p04_dequantize`, `p04_quantize` and `p04_compressed_encode`, asserting the status, the bits/width, and the exact bit patterns and bytes the record states.
  - `compressed_probe.bin`: read both integers with `goose2::get_value` over `goose2::bit_reader` using `p04_compressed_bits` for the widths, require `1` and `142`, both accepted by `p04_dequantize`, `reader_end` true and `bits_read` equal to the `.bits` count; write them back with `put_value` and require the same bytes.
  - Refusals: NaN `7fc00000` and `+Inf` `7f800000` on float32 decode and encode (status `5`), the float64 `+Inf` `7ff0000000000000` (status `5`), a compressed integer `steps + 1` (status `4` from `p04_compressed_decode`, `p04_dequantize` and `p04_compressed_encode`), and an off-range finite write (`p04_quantize(0.0, 10.0, 0.01, 10.5)` is status `4`; a NaN value is status `5`).
- `TestSlot_Goose2_P04FloatsCompressedNegativeControl`: copy `compressed_probe.bin` into `t.TempDir()`, overwrite its first field (the low 10 bits) with `1001` (steps + 1), read that integer with `goose2::get_value`, and require `p04_dequantize(0.0, 10.0, 0.01, integer)` to report status `4` (`value_out_of_range`). Removing the `integer > steps` check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p04-floats-compressed.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p04.goose`, and builds a driver that does `import .p04;` and calls the functions below unqualified, under `goose-v2026.2`. Status codes are the table above. Define exactly:
  - `fn p04_float32_decode(raw: u8[:]) -> i64, u32` and `fn p04_float64_decode(raw: u8[:]) -> i64, u64`: status and the raw bit pattern (little-endian `raw`); `1` (`past_end`) when `raw.len` is below 4 (8), `3` (`trailing_data`) when above, `5` (`non_finite_float`) for an all-ones exponent.
  - `fn p04_float32_encode(bits: u32, out: u8[>..]&) -> i64` and `fn p04_float64_encode(bits: u64, out: u8[>..]&) -> i64`: appends the 4 (8) little-endian bytes and returns `0`, or returns `5` (`non_finite_float`, appending nothing) for an all-ones exponent.
  - `fn p04_compressed_decode(min: f32, max: f32, res: f32, raw: u8[:]) -> i64, u32, i64`: status, integer, wire_bits. With `need = (wire_bits + 7) / 8` it returns, in this order: `1` (`past_end`) when `raw.len < need`, `3` (`trailing_data`) when `raw.len > need`, `2` (`nonzero_padding`) when a padding bit above the field is nonzero, `4` (`value_out_of_range`) when `integer > steps`.
  - `fn p04_compressed_encode(min: f32, max: f32, res: f32, step: u64, out: u8[>..]&) -> i64, i64`: status, wire_bits. Returns `4` (`value_out_of_range`, appending nothing) when `step > steps`: the quantizer's own `if integer > steps: integer := steps` (PACKET-WIRE §2.5) belongs to `p04_quantize`, and this function takes a step index directly, so a step above `steps` is not a quantizer output and the contract refuses it; otherwise appends `(wire_bits + 7) / 8` bytes (the integer LSB-first, zero padding) and returns `0`.
- The driver turns the request's decimal `min`, `max`, `resolution` strings into `f32` (parsed to `f64`, then `as f32`). The public test uses the step and width helpers. The referee also calls quantize and dequantize directly, across multiple parameter triples. The quantizer receives the exact input float32 bit pattern; the dequantizer’s successful result is compared by its float32 bit pattern.
  - `fn p04_compressed_steps(min: f32, max: f32, res: f32) -> u32` and `fn p04_compressed_bits(min: f32, max: f32, res: f32) -> i64`
  - `fn p04_quantize(min: f32, max: f32, res: f32, value: f32) -> i64, u32`: status (`5` NaN or infinite value, `4` finite but outside `[min, max]`) and the integer.
  - `fn p04_dequantize(min: f32, max: f32, res: f32, integer: u32) -> i64, f32`: status (`4` above steps, `5` non-finite result) and the value.

## COMPRESSED DECODE THAT ROUNDS TO INFINITY

`p04_compressed_decode` also refuses with `non_finite_float` (its entry in the refusal table above, by code where this surface returns codes) when dequantizing the decoded step overflows float32 to an infinity. Order: read the integer, refuse `integer > steps` as `value_out_of_range`, then compute the value exactly as PACKET-WIRE-ALGORITHM §3.4 does (each step rounded to float32) and refuse it as `non_finite_float` if it is not finite; return the step only for a finite value. The pinning record is `compressed-float-refuse-decode-rounding-to-infinity` (`third_party/serialize.py/conformance/compressed_float.txt:438`: `bytes FE FF FF`, `expect refused non_finite_float`); the record after it (`compressed-float-accept-finite-decode-below-the-top`) is the accepted neighbour. This section supersedes any list above that omits `non_finite_float` from the compressed decode, and the test must cover both records.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
