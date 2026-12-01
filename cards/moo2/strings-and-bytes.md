---
language: moo2
feature: strings and bytes
slot: p06-strings-bytes
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-a2a0fee2-a5c5-4a3a-85ae-7f080458f697
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_p06-strings-bytes.go, internal/codegen/moo2/runtime/slot_p06-strings-bytes.moo, internal/codegen/moo2/slot_p06-strings-bytes_test.go, compiler/carries_moo2_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

# moo2-p06-strings-bytes

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above: the `moo2` code generation target, registered as `--lang moo2` behind `//go:build schema_leg_moo2` (compiler/target_moo2.go). It emits Moo 1.3.0 scripts from `internal/codegen/moo2` (docs/PORT-MOO2.md). Moo 1.3.0 is specified under `docs/lang/moo/` (README.md, DESIGN.md, DETERMINISM.md, PATCHES.md); read those pages before writing Moo. A Moo `number` is Q48.16 fixed point: integers below 2^47 are exact, and arithmetic saturates instead of wrapping, so a 64-bit value must be held as two 32-bit halves `(lo, hi)` (value = lo + hi * 2^32, as the foundation does) or as a decimal string, never as one number: `tonumber` and decimal literals round to Q48.16, so a 20-digit decimal string must be converted digit by digit over the two halves (multiply-by-10-and-add with a carry out of the low half; repeated division by 10 for the way back), and nothing in the foundation does this for you. `bit32` supplies 32-bit bitwise operations on integer-valued numbers (results in 0..2^32-1); `//` is floor division. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/moo2/slot_p06-strings-bytes.go` registers `registerSlot("p06-strings-bytes", func() error { return unimplementedSlot("p06-strings-bytes") })`. Nothing at base calls the registered hook. `Generate` (in the shared `internal/codegen/moo2/moo2.go`, outside PATHS) refuses `string(N)` and `bytes(N)` fields in `classify` ("not ported yet"); this card cannot change that and does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/moo2/runtime/slot_p06-strings-bytes.moo` is used in two ways, and must work in both:
  1. `runtimeSource` (`internal/codegen/moo2/runtime.go`) concatenates `runtime.moo` and every `runtime/slot_*.moo` (in file-name order: other slot stubs come before and after this one), then the generated sources and the test driver, into ONE chunk. In that chunk `Moo2` is the runtime's top-level local table. A top-level `return` here would end the chunk's syntax and break every moo2 test, and a top-level `local` here shares the chunk's scope with every other slot file, so keep your helpers inside a function (or `do ... end`) and give any top-level name a slot prefix (for example `local P06 = (function() ... return { encode = encode, decode = decode } end)()`).
  2. The trial driver loads the same file on its own (contract below), where `Moo2` is nil and no foundation function exists.
  So the module must be self-contained (its own bit packing over Moo's standard library) and must guard the two uses on `Moo2`, for example `if Moo2 ~= nil then Moo2.p06_strings_bytes = P06 else return P06 end` (a `return` inside a block is legal anywhere; `Moo2.p06_strings_bytes` is a free name, nothing at base uses it). The base stub's unguarded `function Moo2.slot_p06_strings_bytes()` would fail standalone; replace it. The foundation suite (`go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`) must stay green.
- Foundation runtime (`internal/codegen/moo2/runtime.moo`, for reference: the packet stream as the foundation writes it): `Moo2.writer_new(maxbytes)`, `Moo2.put_value(w, lo, hi, n)` (n in 1..64; low 32-bit group first), `Moo2.finish(w)` returns `(bytes, bits_written)`; `Moo2.reader_new(data, num_bytes)`, `Moo2.get_value(r, n)` returns `(lo, hi)`, `r.bits_read`, `Moo2.end_read(r)` (packet end: a whole trailing byte or nonzero unused bits refuse). These exist only in the chunk, not standalone.
- `compiler/carries_moo2_p06-strings-bytes.go` stays as it is.
- `internal/codegen/moo2/foundation_test.go` (same package and build tag) provides `moo2run(t, generated, driver)` and `mustPass(t, generated, driver)` (runs runtime + generated + driver as one chunk under `moo`; `mustPass` requires exit 0 and `PASS` on stdout), `mooBinary(t)`, `mooBytes(b)` (a Moo string literal of raw bytes) and `readFixture(t, rel)` (a path relative to the repository root). `slotRuntimeFS` (runtime.go) embeds `runtime/*.moo`.

## THE STANDARD

docs/SPEC.md §4.3, §4.7 and §5, and docs/PACKET-WIRE-ALGORITHM.md §1.2 (ALIGN), §1.3 (BYTES), §2.1 (bits_required), §2.4 (row `string(N)` / `bytes(N)`), §3 (READ_PACKET and END, at the top of §3), §3.3 (rows `bytes(N)`, `string(N)`) and §3.6 (`string(N)` content):

- `string(N)` / `bytes(N)`: the length rides as a ranged integer over [0, N] (`bits_required(0, N)` bits, LSB-first), then ALIGN (zero bits up to the next byte boundary; on read nonzero padding refuses), then the used bytes. Length 0 still aligns.
- Read: too few bits for the length refuses `past_end`; a length above N refuses `value_out_of_range`; a set ALIGN padding bit refuses `nonzero_padding` (the align comes before the payload, so this wins over a truncated payload: `third_party/serialize.py/conformance/string.txt` line 505); too few bytes left for the payload refuses `past_end`; then, for `string` only, a 0x00 anywhere in the used bytes refuses `embedded_nul`, then malformed UTF-8 (Unicode Table 3-7: overlongs, surrogates `ED A0..BF`, code points above 10FFFF, truncated sequences, bare continuations, `0xFE`/`0xFF`) refuses `invalid_utf8`; finally END (a whole byte left after the payload refuses `trailing_data`). `bytes` has neither content check.
- Write (Moo refuses in every build, SPEC §5.1): a payload longer than N refuses `invalid_value`; for `string`, then `embedded_nul`, then `invalid_utf8`.
- Refusal names. The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` END writes a bare REFUSE, `docs/SPEC.md` §5.1 rows 4 and 8 say only "refused", and SPEC §5.1 row 10's read-side `out_of_range` is not accepted. Every refusal this card returns is a single string value (no second return value), one of:
  - `past_end`: a read past the packet end (`third_party/serialize.py/conformance/end.txt` line 153, `third_party/serialize.py/conformance/bits.txt` line 154);
  - `trailing_data`: a whole byte or more left after the object, checked before the final byte's padding (`third_party/serialize.py/conformance/end.txt` lines 11 and 178);
  - `nonzero_padding`: a set unused bit in the final byte (`third_party/serialize.py/conformance/end.txt` line 14) or in an ALIGN's padding (`third_party/serialize.py/conformance/align.txt` line 86, `third_party/serialize.py/conformance/string.txt` line 137);
  - `value_out_of_range` (read side): a decoded length above N (`third_party/serialize.py/conformance/string.txt` line 121, `third_party/serialize.py/conformance/compressed_float.txt` line 110);
  - `invalid_value` (write side): a caller payload longer than N (docs/SPEC.md §5.1 line 2645, row 10's write-side name; this contract's choice for a write-side length refusal);
  - `embedded_nul`: a 0x00 in a string's used bytes (`third_party/serialize.py/conformance/string.txt` line 167);
  - `invalid_utf8`: ill-formed UTF-8 in a string's used bytes (`third_party/serialize.py/conformance/string.txt` line 212);
- `Moo2.utf8_valid(s, start, len)` in the foundation runtime is a Table 3-7 checker, but it exists only in the chunk; the standalone module needs its own.
- Never hardcode fixture bytes in the runtime or the test (read them with `readFixture`). Keep the runtime byte-deterministic.

## THE TASK

Vectors:

- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the golden of `Chat` in `examples/Wire.schema`: `text string(MaxChatLength)` with `MaxChatLength = 256` (`examples/Constants.schema`), so a 9-bit length, 7 bits of align padding, then the payload. It decodes to the 11-byte text `wire parity` in 104 bits; encoding that text with N = 256 must reproduce the 13 bytes. In chunk mode, read it over the foundation reader (`Moo2.reader_new`, `Moo2.get_value`/`Moo2.get_bits`, `Moo2.align_read`, `r.bits_read`, `Moo2.end_read`) and write it back with the foundation writer (`Moo2.writer_new`, `Moo2.put_bits`, `Moo2.align_write`, `Moo2.finish`; there is no foundation put-bytes, so write payload bytes 8 bits at a time after the align), asserting the text, the 104 bits and the bytes.
- Standalone, with N = 15 (4-bit length): the empty string encodes to one zero byte in 8 bits and decodes back; `bytes` payload `"\x00\xff"` encodes to `"\x02\x00\xff"` in 24 bits and decodes back (no content check for bytes).
- Refusals (standalone, N = 15 unless stated): string payloads `"a\x00b"` -> `"embedded_nul"`, `"\xc0\xaf"` (overlong) -> `"invalid_utf8"`, `"\xed\xa0\x80"` (surrogate) -> `"invalid_utf8"`, `"\xf4\x90\x80\x80"` (above 10FFFF) -> `"invalid_utf8"`, on encode and (as their wire form) on decode; a 16-byte payload -> `"invalid_value"` on encode; chat.bin decoded with N = 10 -> `"value_out_of_range"`; chat.bin without its last byte -> `"past_end"`, with an extra byte -> `"trailing_data"`, and with an align padding bit set (second byte ORed with `0x02`) -> `"nonzero_padding"`.
Tests, in `internal/codegen/moo2/slot_p06-strings-bytes_test.go` (at base it holds the two test functions below, each a `t.Fatalf` stub; replace their bodies). Every Moo driver raises `error(...)` on a mismatch and prints a line containing `PASS` at the end:

- `TestSlot_Moo2_P06StringsBytes`:
  - With `mustPass(t, nil, driver)`, run the chunk-mode checks below against your runtime as it is published in the chunk (the same table the standalone file returns, for example `Moo2.p06_strings_bytes`, with the same functions and return conventions as the contract below).
  - Load the standalone file exactly as the trial driver does: write it from `slotRuntimeFS` into `t.TempDir()`, then run `moo slot_p06-strings-bytes.moo` (must exit 0) and a `main.moo` beside it that does `require("./slot_p06-strings-bytes")` and runs the vectors and refusals below through the contract functions (pass fixture bytes in with `mooBytes`).
- `TestSlot_Moo2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, overwrite one used payload byte of the copy with 0x00 (for example the byte at index 4), and require decoding the copy as `string(256)` to refuse as `"embedded_nul"`, while the untouched golden decodes. Removing the embedded-NUL check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC MOO CALL SURFACE).
- The referee copies `internal/codegen/moo2/runtime/slot_p06-strings-bytes.moo` alone into an empty directory beside its trusted driver. It requires `moo slot_p06-strings-bytes.moo` to exit 0, then loads the file with `require("./slot_p06-strings-bytes")` on `moo-v1.3.0`. The module must return the table `{ encode = encode, decode = decode }`; no other file of yours is present. Neither function may raise on the inputs below.
  - `decode(layout, max, raw)`: `layout` is `"string"` or `"bytes"`, `max` the integer N (0 <= N < 2^31), `raw` the packet bytes (one field, a whole packet). On success returns two values, `(payload, bits)`: the used bytes as a byte string and the logical bit count (length bits + align + 8 * length). Refusals (one string, in the read order of THE STANDARD): `"past_end"`, `"value_out_of_range"`, `"nonzero_padding"`, `"past_end"`, `"embedded_nul"`, `"invalid_utf8"`, `"trailing_data"`.
  - `encode(layout, max, payload)`: `payload` is a byte string. On success returns `(raw, bits)`: the packet bytes and the bit count. Refusals: `"invalid_value"`, then (string only) `"embedded_nul"`, then `"invalid_utf8"`.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Strings and bytes carry a ranged length then the used bytes with ALIGN inside the primitive; a length of zero still aligns. A string adds the embedded-NUL check then UTF-8 Table 3-7 (overlongs, surrogates, above 10FFFF, 0xFE/0xFF refuse); bytes carries neither check.

## REPORT

When the slot is done, report the DONE-WHEN command exiting 0, confirm the foundation suite (`-skip TestSlot_`) is still green, and list the edited files in PATHS.
