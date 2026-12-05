---
language: goose2
feature: 128-bit integers and fixed point
slot: p05-int128-fixed
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
revision: 4
canary: sprint-cards-6e187e90-e040-492d-b1c7-b921c9ee3d50
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 86c95d4f972e57c3c7522f56140c59cef243132ec8e68266784c439a2b68f1a5
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p05-int128-fixed.go, internal/codegen/goose2/runtime/slot_p05-int128-fixed.goose, internal/codegen/goose2/slot_p05-int128-fixed_test.go, compiler/carries_goose2_p05-int128-fixed.go
NEEDS: none
TEST: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P05Int128Fixed(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p05-int128-fixed surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p05-int128-fixed.go` only calls `registerSlot("p05-int128-fixed")`. The shared emitter `goose2.go` (outside PATHS) refuses every construct this slot names, so a slot hook cannot change that and this card does not touch `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p05-int128-fixed.goose` is a comment-only stub. It is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no `import` line, no use of any other runtime declaration (`BitReader`, `get_value`, ...), and names that cannot collide with the core or with other slot files (prefix every declaration with `p05_`).
- Core runtime (goose2::), usable from tests: `bit_reader(data)`, `get_value(r, n) -> u64` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read`, `reader_end(r) -> bool`, `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `w.bits_written`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p05-int128-fixed.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`), `mustContain(t, got, want)` and `emit(t, base, schemaText)`. The slot test at base is `package goose2` with the `//go:build schema_leg_goose2` tag; keep the tag and change its package clause to `goose2_test` to use them. The test runs in the package directory, so `os.ReadFile("runtime/slot_p05-int128-fixed.goose")` reads the slot file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint128`, `int128`, `fixed(I,F)` and `ufixed(I,F)` rows), §4.6 (the equal-bound rule) and `docs/PACKET-WIRE-ALGORITHM.md` §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.1 (`bits_required`), §2.4 (`WRITE_SCALAR`) and §3 (`END`).

- A bare `uint128` is exactly 128 raw bits, little-endian: the value itself, no offset.
- A ranged `int128 | min = MIN, max = MAX` rides as the unsigned offset `value - MIN` in `bits_required(0, MAX - MIN)` bits: `bits_required` is the smallest bit count holding the span, and 0 bits when `MIN == MAX`. A read whose offset is above the span refuses; it never clamps.
- A `fixed(I,F)` or `ufixed(I,F)` field takes a raw scaled integer (the whole-unit value times `2^F`). With whole-unit bounds `MIN`/`MAX` the raw bounds are `MIN * 2^F` and `MAX * 2^F`, and the wire is the unsigned offset `raw - MIN * 2^F` in `bits_required(0, (MAX - MIN) * 2^F)` bits — the same ranged-offset encoding, at the scaled bounds. The declared storage width `I + F` bounds the declaration, not the wire width.
- Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero.
- Goose has no integer wider than 64 bits: carry wide values in a wide representation of your choice (little-endian byte limbs are the natural one), and never let a value pass through a single `u64`/`i64` where it can overflow. The wide values cross the call surface as canonical decimal byte strings, because no Goose integer holds them.

Refusals: this card's tokens are `value_out_of_range` (a read offset above its span), `invalid_value` (a write-side value outside its domain), `past_end`, `trailing_data` and `nonzero_padding` (in stream order: the field read first, so `past_end` and then `value_out_of_range` win over the end checks; then §3 `END`, which refuses a whole byte left after the field as `trailing_data` before it checks the final byte's unused bits for `nonzero_padding`). The slot functions return an `i64` status; each code is exactly one token (the driver prints `refuse <token>`):

| code | token | when |
|---|---|---|
| `0` | (none) | accepted |
| `1` | `past_end` | a packet shorter than the field |
| `2` | `nonzero_padding` | a set unused bit in the final byte |
| `3` | `trailing_data` | a whole byte left after the field |
| `4` | `value_out_of_range` | a read offset above its span |
| `5` | `invalid_value` | a write-side value outside its domain |

A write outside its domain refuses as `invalid_value`: an `int128` value below `MIN` or above `MAX`, a `uint128` value below zero or above `2^128 - 1`, a scaled fixed raw outside its raw bounds. `p05_encode_uint128` is handed `value` as the canonical base-10 token itself, a byte string of any length, so `-1` and `340282366920938463463374607431768211456` (`2^128`, a 129-bit value) both reach it and both return status `5`; neither wraps, clamps nor truncates.

Never hardcode a fixture's bytes or bit counts in the runtime or the test.

## THE TASK

Tests, in `internal/codegen/goose2/slot_p05-int128-fixed_test.go`:

- `TestSlot_Goose2_P05Int128Fixed`:
  - Compile the slot file alone exactly as the trial driver does: pass its text as `p05.goose` beside a `main.goose` that starts with `import .p05;` and does not import `goose2`, and run it with `goose2run`. Also run `goose check` on the slot file in an empty `t.TempDir()` with the binary `goose2run` uses (`GOOSE`, else `goose` on PATH, else `$GOOSE`) and require it to succeed.
  - Read every corpus file from the repository at test time. Run every record of `third_party/serialize.py/conformance/int128.txt`, `uint128.txt` and `fixed.txt` as one field at bit zero in a whole packet: an accepted record must decode to exactly that value and bit count and re-encode to the same bytes; a refused record must refuse with the record's own token (`value_out_of_range`, `past_end`). The `fixed` records' `min`/`max` are whole-unit bounds. The worked example: `fixed` with `I = 8, F = 8, min = -100, max = 100` and raw value `-832` encodes to `ok 16 c060` and decodes back to `-832`. Also prove: a write outside its domain refuses as `invalid_value` (an `int128` value below `MIN` or above `MAX`, a scaled fixed raw outside its raw bounds), a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`. Print every verdict, refusals included, and assert the markers on the Go side.
- `TestSlot_Goose2_P05Int128FixedNegativeControl`: take an accepted `fixed` record's packet in memory, add one to its offset (the first byte, for the Q8.8 worked example giving offset one past a value the reader accepts — use a record whose offset is below the span), and require the read to refuse or land on a different value than the unmodified packet, while the unmodified packet read the same way gives the record's value. Never modify a checked-in fixture.

Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p05-int128-fixed.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p05.goose`, and builds a driver that does `import .p05;` and calls these functions unqualified, under `goose-v2026.2`. Define exactly:
  - `fn p05_encode_uint128(value: u8[:], out: u8[>..]&) -> i64, i64`
  - `fn p05_decode_uint128(raw: u8[:], out: u8[>..]&) -> i64, i64`
  - `fn p05_encode_int128(min: u8[:], max: u8[:], value: u8[:], out: u8[>..]&) -> i64, i64`
  - `fn p05_decode_int128(min: u8[:], max: u8[:], raw: u8[:], out: u8[>..]&) -> i64, i64`
  - `fn p05_encode_fixed(integer_bits: i64, fraction_bits: i64, min: u8[:], max: u8[:], raw_value: u8[:], out: u8[>..]&) -> i64, i64`
  - `fn p05_decode_fixed(integer_bits: i64, fraction_bits: i64, min: u8[:], max: u8[:], raw: u8[:], out: u8[>..]&) -> i64, i64`
  - `fn p05_encode_ufixed(integer_bits: i64, fraction_bits: i64, min: u8[:], max: u8[:], raw_value: u8[:], out: u8[>..]&) -> i64, i64`
  - `fn p05_decode_ufixed(integer_bits: i64, fraction_bits: i64, min: u8[:], max: u8[:], raw: u8[:], out: u8[>..]&) -> i64, i64`
- Each function returns `status, bits`. On encode success `out` receives the packet bytes; on decode success `out` receives the canonical decimal value as bytes. On refusal `out` is untouched and the token is the status table's. The `integer_bits` argument bounds the declaration only and does not change the wire.
- The referee's driver passes the request as a token line (tokens arrive as one line on stdin, and as program arguments after `--`): `encode uint128 VALUE` / `decode uint128 HEX`; `encode int128 MIN MAX VALUE` / `decode int128 MIN MAX HEX`; `encode fixed I F MIN MAX RAW` / `decode fixed I F MIN MAX HEX`; `encode ufixed I F MIN MAX RAW` / `decode ufixed I F MIN MAX HEX`. `encode` returns `ok BITS HEX`; `decode` returns `ok BITS INTEGER`; a refusal returns `refuse <token>`. Numeric tokens are canonical base-10 integers; byte tokens are lowercase hex, or a single hyphen for empty input or output.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
