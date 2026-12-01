---
language: goose2
feature: strings and bytes
slot: p06-strings-bytes
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-59d332c8-288b-417e-9a79-7d81b74823c3
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p06-strings-bytes.go, internal/codegen/goose2/runtime/slot_p06-strings-bytes.goose, internal/codegen/goose2/slot_p06-strings-bytes_test.go, compiler/carries_goose2_p06-strings-bytes.go
NEEDS: none
TEST: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p06-strings-bytes.go` only calls `registerSlot("p06-strings-bytes")`. The shared emitter `goose2.go` (outside PATHS) refuses packet `string(N)`/`bytes(N)` fields ("not yet ported (bool and bare uint8..uint64 only)"). A slot hook cannot change that, so this card does not reach `Generate`: it is the runtime primitive and its test. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p06-strings-bytes.goose` is a comment-only stub. It is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no `import` line, no use of any other runtime declaration (the core's `utf8_valid`, `BitReader`, ... are not there when the file is compiled alone), and names that cannot collide with the core or with other slot files (prefix every declaration with `p06_`).
- Core runtime (goose2::), usable from tests: `bit_reader(data)`, `get_value(r, n) -> u64`, `reader_end(r) -> bool`, `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p06-strings-bytes.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`) and `mustContain(t, got, want)`. The slot test at base is `package goose2` with the `//go:build schema_leg_goose2` tag; keep the tag and change its package clause to `goose2_test` to use them. The test runs in the package directory, so `os.ReadFile("runtime/slot_p06-strings-bytes.goose")` reads the slot file.

## THE STANDARD

Work only from the specification, never from an existing port. The port plan is `docs/PORT-GOOSE2.md`. This slot is governed by `docs/SPEC.md` §4.3, §4.7, §5 and `docs/PACKET-WIRE-ALGORITHM.md` §1.2, §1.3, §2.4 (the `string(N)` / `bytes(N)` row), §3.6.

- `string(N)` / `bytes(N)`: the length as PUT_RANGED(length, 0, N) (`bitlen(N)` bits, LSB-first; zero bits when N is 0), then ALIGN (zero bits up to the next byte boundary; a reader refuses a nonzero padding bit as `nonzero_padding`), then the `length` payload bytes. Length 0 still aligns.
- A packet holding one such field is exactly `ceil(bitlen(N) / 8) + length` bytes; read refuses a shorter (truncated) input as `past_end` and a longer one as `trailing_data`.
- Read order: too few bits for the length field (`past_end`); length above N (`value_out_of_range`); nonzero ALIGN padding (`nonzero_padding`); payload past the end (`past_end`) or bytes after it (`trailing_data`); then, for `string` only, a 0x00 anywhere in the payload (`embedded_nul`), then ill-formed UTF-8 by Unicode Table 3-7 (`invalid_utf8`: overlongs, surrogates `ED A0..BF`, above U+10FFFF, `F5..FF`, `C0`/`C1`, lone or missing continuation bytes). `bytes` gets neither text check.
- Write (Goose refuses in every build, SPEC §5.1): payload length above N (SPEC §5.1 row 4), and for `string` a 0x00 byte or ill-formed UTF-8 (row 8), in that order; SPEC says only "refused", and the tokens this card uses (`value_out_of_range`, `embedded_nul`, `invalid_utf8`) are the corpus's (table below).
- Never hardcode fixture bytes: the test reads the fixtures from the workspace.

Refusals: the referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` writes a bare REFUSE and `docs/SPEC.md` §5.1 says only "refused" for these rows, and SPEC §5.1 row 10's recommended `out_of_range` is not what the referee accepts. This card uses `value_out_of_range` for both directions. The slot functions return an `i64` status; each code is exactly one token (the driver prints `refuse <token>`):

| code | token | when | spelled at BASE |
|---|---|---|---|
| `0` | (none) | accepted | |
| `1` | `past_end` | the read needs bits past the end of the input (too short, truncated) | `third_party/serialize.py/conformance/float.txt:170`, `string.txt:151` |
| `2` | `nonzero_padding` | a nonzero padding bit (unused high bits of the final byte, or ALIGN padding) | `third_party/serialize.py/conformance/end.txt:14` (header) and its records, `align.txt:86` |
| `3` | `trailing_data` | a whole byte or more left after the object | `third_party/serialize.py/conformance/end.txt:11` (header), `end.txt:39` |
| `4` | `value_out_of_range` | READ: a length above N; WRITE: a payload longer than N | `third_party/serialize.py/conformance/string.txt:121`, `compressed_float.txt:110` |
| `6` | `embedded_nul` | a 0x00 byte in a `string` payload, on read and on write | `third_party/serialize.py/conformance/string.txt:167` |
| `7` | `invalid_utf8` | ill-formed UTF-8 in a `string` payload, on read and on write | `third_party/serialize.py/conformance/string.txt:212` |

## THE TASK

Corpus:

- `testdata/wire/chat.bin` (`testdata/wire/chat.bits` holds `104`) is the golden of `Chat` in `examples/Wire.schema`: `text string(MaxChatLength)` with `MaxChatLength = 256` (`examples/Constants.schema`), so a 9-bit length, 7 padding bits, then the payload `wire parity` (11 bytes).
- `third_party/serialize.py/conformance/string.txt`: records separated by blank lines, `#` comment lines, all `operation string`. `param buffer_size = B` means `string(B - 1)` (the length is serialized over `[0, B - 1]`; `buffer_size = 1` is a zero-bit length field). `bytes` is the wire as uppercase hex pairs separated by spaces (nothing after `bytes` for an empty stream). `expect value = ...` is an accept whose payload is those hex pairs (empty for the empty string) and `consumed` is the bit count; `expect refused <token>` is a refusal whose status must be that token's code in the table above (`value_out_of_range` `4`, `nonzero_padding` `2`, `past_end` `1`, `embedded_nul` `6`, `invalid_utf8` `7`). A record with `writer canonical` must also encode its payload back to exactly its bytes.
- `third_party/serialize.py/conformance/bytes.txt` is classic fixed-count `serialize_bytes` (no length prefix), not `bytes(N)`: do not use it.

Tests, in `internal/codegen/goose2/slot_p06-strings-bytes_test.go`:

- `TestSlot_Goose2_P06StringsBytes`:
  - Compile the slot file alone exactly as the trial driver does: pass its text as `p06.goose` beside a `main.goose` that starts with `import .p06;` and does not import `goose2` (generate the Goose source from the corpus in Go), plus any fixture read with `embed_file`, and run it with `goose2run`. `goose2run` also writes `goose2.goose` into the directory, but a Goose program compiles only the files its root imports, so the slot file is compiled alone, as in the trial (an accidental use of a core name fails to compile). Also run `goose check p06.goose` on the slot file in an empty `t.TempDir()` with the binary `goose2run` uses (`GOOSE`, else `goose` on PATH, else `/opt/nova/sdk/goose-v2026.2/goose`) and require it to succeed.
  - `chat.bin`: `p06_decode(true, 256, ...)` gives payload `wire parity` and the `.bits` count; `p06_encode` of that payload gives the file's bytes.
  - Every `string.txt` record, asserting status, payload and bit count, and the canonical re-encode.
  - The same payloads as `bytes`: a payload with an interior `00` (for example `41 00 42`, max 16) round-trips through `p06_decode(false, ...)`/`p06_encode(false, ...)`.
  - Refusals: a 0x00 inside a string payload (decode and encode, status `6`), overlong UTF-8 `C0 AF` (decode and encode, status `7`), length one above N (decode and encode, status `4`), nonzero padding (status `2`), a truncated payload (status `1`) and one extra byte after the payload (status `3`).
- `TestSlot_Goose2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, overwrite one payload byte of the copy with `0x00`, and require `p06_decode(true, 256, ...)` to report status `6` (`embedded_nul`). Removing the embedded-NUL check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p06-strings-bytes.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p06.goose`, and builds a driver that does `import .p06;` and calls these two functions unqualified, under `goose-v2026.2`. Status codes are the table above. Define exactly:
  - `fn p06_decode(text: bool, max: i64, raw: u8[:], out: u8[>..]&) -> i64, i64`: `text` is true for `string(max)`, false for `bytes(max)`; `max` is the declared N (`max >= 0`). Returns status and the bits consumed (`8 * raw.len` on success), appending the payload to `out` only on success.
  - `fn p06_encode(text: bool, max: i64, payload: u8[:], out: u8[>..]&) -> i64, i64`: returns status and the bit count of the packet written, appending exactly that many bits' worth of bytes (length, zero padding, payload) to `out` on success.
- Never clamp, never truncate a payload to fit.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
