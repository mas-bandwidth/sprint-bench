---
language: lobster2
feature: strings and bytes
slot: p06-strings-bytes
base: c2b8f453befb1d5562d376f4b4ba9e9990889b04
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-6cbf4d3e-4e0d-494b-b87e-a43bc19d0a2c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c2b8f453befb1d5562d376f4b4ba9e9990889b04
PATHS: internal/codegen/lobster2/slot_p06-strings-bytes.go, internal/codegen/lobster2/runtime/slot_p06-strings-bytes.lobster, internal/codegen/lobster2/slot_p06-strings-bytes_test.go, compiler/carries_lobster2_p06-strings-bytes.go
NEEDS: none
TEST: env LOBSTER=/opt/nova/sdk/lobster-v2026.8/bin/lobster go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/lobster2/
DONE-WHEN: env LOBSTER=/opt/nova/sdk/lobster-v2026.8/bin/lobster go test -tags schema_leg_lobster2 -v -count=1 -run "^TestSlot_Lobster2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/lobster2/
TAGS: lang=lobster2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=c2b8f453befb1d5562d376f4b4ba9e9990889b04

THE REPOSITORY. mas-bandwidth/schema at the BASE commit above. The `lobster2` backend of the schema compiler emits Lobster source for the v2026.8 toolchain (`docs/PORT-LOBSTER2.md`); this card wires slot `p06-strings-bytes` (surface `packet`): `string(N)` and `bytes(N)` fields on the packet wire. The foundation carries `bool` and bare `uint8..uint64` on the packet wire and the Form-1 table frame. Edit exactly the files in PATHS.

What is at base, and what it means for this card:
- `internal/codegen/lobster2/slot_p06-strings-bytes.go` registers `slotP06StringsBytes` with `registerSlot`; the hook returns `slotUnimplemented("p06-strings-bytes")`. Nothing at base calls slot hooks, and `Generate` (in the shared `internal/codegen/lobster2/lobster2.go`, outside PATHS) refuses in `scalarWire` every field that is not a `bool` or a bare 8/16/32/64-bit integer, so every `string(N)` and `bytes(N)` field is "not yet ported (type kind ...)". This card therefore does not reach `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/lobster2/runtime/slot_p06-strings-bytes.lobster` is not embedded or imported by anything at base; the emitted files' runtime is `wire.lobster` (`RuntimeSource()`). The trial driver compiles this file ALONE (contract below), so it must import nothing (no `import wire`) and be self-contained: write its own bit packing and its own strict UTF-8 check (`wire.lobster`'s `utf8_ok` is a model of Table 3-7, but the slot file cannot import it). Prefix every top-level name in it with `p06_` (functions, classes, globals): a test's `main.lobster` may import `wire` beside it, and `wire.lobster` already defines `bitreader`, `bitwriter`, `utf8_ok`, `put_leb128`, `fnv1a64` and more.
- `wire.lobster`: `bitreader { data: s, num_bytes: s.length }` with `r.get_value(n)` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read` and `r.end()` (packet end: false on a trailing byte or nonzero padding); `bitwriter {}` with `w.put_value(v, n)`, `w.finish() -> string` and `w.bits_written`. `read_file(name)` returns the file's bytes, or nil.
- `compiler/carries_lobster2_p06-strings-bytes.go` stays as it is: no carry key in `compiler/carries.go` names a packet construct.
- `internal/codegen/lobster2/foundation_test.go` (same package and build tag) provides `lobster2run(t, files)`, which writes `wire.lobster` plus `files` into a temp dir, runs `main.lobster`, fails the test on a nonzero exit and returns stdout and stderr. It also provides `fixture(t, rel)` (a path from the repository root) and `compileUnit(t, schema)`. Keep driver logic inside a `def`: top-level code that reassigns a `var` inside a loop body can fail to compile. Lobster prints compile warnings (an unused variable, a `var` never reassigned) on stdout ahead of the program's output, so find your markers with `strings.Contains`, not by line position; give a multi-value binding you do not use a name that starts with `_` (`let v, _at = read_uint32_le(s, 0)`), a different one each time: a name, `_` included, can be bound only once per scope.

THE STANDARD. The porting contract is `docs/PORT-LOBSTER2.md`. The wire law for this slot is docs/SPEC.md §4.3 and §5 (trust model), and docs/PACKET-WIRE-ALGORITHM.md §1.2 (ALIGN), §1.3 (BYTES), §2.1 (bits_required), §2.4 (the `string(N)` / `bytes(N)` row), §3.3 and §3.6 (`string(N)` content). Read `docs/lang/lobster/` (`language_reference.md`, `language_spec.md`, `type_checker.md`, and `builtin_functions_reference.html` for the byte builtins: `read_uint8_le`, `write_int8_le`, `write_substring`, `substring`, `ensure_size`). `int` is signed 64-bit, `string` is the byte buffer (any byte value, `0x00` included), and the bitwise operators are signed: mask every shift. Never hardcode a fixture's bytes or bit counts in the runtime or the test.
- `string(N)` / `bytes(N)`: the used length as `PUT_RANGED(length, 0, N)` (`bits_required(0, N)` bits, the bit length of N, LSB-first), then `PUT_BYTES`: ALIGN to the next byte boundary with zero bits (inside the primitive: a length of 0 still aligns), then the used bytes. Nothing past the used length is written.
- Read: the length first; length bits past the end refuse as `past_end` (`string.txt:145`); a length above N refuses as `value_out_of_range` (`string.txt:121`); nonzero alignment padding refuses as `nonzero_padding` (`string.txt:137`); a payload that runs past the end refuses as `past_end`. Then, for `string(N)` only and over the used bytes only (rules in `docs/SPEC.md` §4.7 and `docs/PACKET-WIRE-ALGORITHM.md` §3.6; tokens spelled by `third_party/serialize.py/conformance/string.txt`): any `0x00` refuses as `embedded_nul` (`string.txt:167`), then ill-formed UTF-8 under Unicode Table 3-7 refuses as `invalid_utf8` (`string.txt:212`: overlong forms, encoded surrogates, code points above U+10FFFF, truncated sequences, bare continuation bytes, `0xFE`/`0xFF`). `bytes(N)` has neither content check. After the field the packet end holds (`docs/PACKET-WIRE-ALGORITHM.md` §3 END; token in `third_party/serialize.py/conformance/end.txt:11,39`): a byte left over refuses as `trailing_data`.
- Write: a length above N is refused as `invalid_value` (`docs/SPEC.md` §5.1 line 2645, row 10's write-side name, chosen here for row 4); for `string(N)` an interior `0x00` is refused as `embedded_nul` (`string.txt:167`) and ill-formed UTF-8 as `invalid_utf8` (`string.txt:212`; SPEC §5.1 row 8 says only "refused"). This card's trial surface returns status codes and never asserts, so all checks run in every build, never truncated or repaired.

THE TASK. Corpus:
- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the golden of `Chat` in `examples/Wire.schema`: one field `text string(MaxChatLength)`, with `const MaxChatLength = 256` in `examples/Constants.schema`, so a 9-bit length, 7 zero padding bits, then the used bytes. Its text is `wire parity` (11 bytes).
- `third_party/serialize.py/conformance/string.txt`: records separated by blank lines, `#` lines are comments. Every record is `operation string` with `param buffer_size = B`: the classic string's length range is `[0, B - 1]`, so it is this card's `string(N)` with `N = B - 1` (B = 16 gives the 4-bit length). `bytes` (hex byte pairs) is the packet; the record expects `expect value = ...` (the used bytes as hex pairs, empty for the empty string; the packet ends exactly after them) or `expect refused R`, with R one of `value_out_of_range`, `embedded_nul`, `invalid_utf8`, `nonzero_padding`, `past_end`: the same names this card's read returns.
- `third_party/serialize.py/conformance/bytes.txt` is not a vector for this card's call surface: its records are the bare BYTES primitive with a known `count` and no length prefix.

Tests, in `internal/codegen/lobster2/slot_p06-strings-bytes_test.go`:
- `TestSlot_Lobster2_P06StringsBytes`:
  - With `lobster2run`, pass `chat.bin`, the slot file (read from `runtime/slot_p06-strings-bytes.lobster`) and a `main.lobster` that imports `"slot_p06-strings-bytes.lobster"`. Decode it with `p06_decode(true, 256, ...)`, print the text and the bit count; the Go side asserts `wire parity` and the count against the `.bits` file. Encode the text back with `p06_encode`: the same 13 bytes and bit count.
  - Every string.txt record through `p06_decode(true, B - 1, ...)` with the mapping above, and every accepted payload back through `p06_encode` to the record's bytes. Parse the records in Go and generate the Lobster calls, or embed the file and parse it in Lobster.
  - `bytes(N)` round trips that `string(N)` refuses: a payload containing `0x00` and `0xff` bytes, and the empty payload (one aligned length byte for N = 8).
  - Refusals by status code (table below): an interior `0x00` in the used bytes of a string (`embedded_nul`, decode and encode), the overlong `0xC0 0xAF` (`invalid_utf8`, decode and encode), a length one above N (`value_out_of_range` on decode, `invalid_value` on encode), nonzero alignment padding (`nonzero_padding`), a truncated payload (`past_end`) and an extra byte after the payload (`trailing_data`).
- `TestSlot_Lobster2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, overwrite one of its used text bytes with `0x00`, and require the read to refuse as `embedded_nul`. Removing the interior-null check must turn this test red, never a silent accept.

## TRIAL DRIVER CONTRACT (PUBLIC LOBSTER CALL SURFACE).
- The referee copies `internal/codegen/lobster2/runtime/slot_p06-strings-bytes.lobster` alone into an empty directory. It compiles it with `lobster --pak`, then builds a driver that does `import "slot_p06-strings-bytes.lobster"` and calls `p06_decode`/`p06_encode`, under `lobster-v2026.8`. Define exactly:
  - `def p06_decode(is_string: bool, max: int, raw: string) -> int, string, int:`
  - `def p06_encode(is_string: bool, max: int, payload: string) -> int, string, int:`
- `is_string` is `true` for `string(N)` and `false` for `bytes(N)`; `max` is N (`0..65535`); `raw` is a binary string of packet bytes holding exactly one field; `payload` is the used bytes to write.
- The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` END writes a bare REFUSE, `docs/SPEC.md` §5.1 rows 4 and 8 say only "refused", and SPEC §5.1 row 10's read-side `out_of_range` is not accepted. The first returned `int` is `status`: `0` is ok, and every nonzero status returns one refusal token. On a refusal the other two results are ignored but keep their declared types (for example `return 4, "", 0`).

  | return shape | token | where the token is spelled at BASE |
  |---|---|---|
  | returns status 1 | `past_end` | the length or the payload runs past the end: `third_party/serialize.py/conformance/string.txt:145` |
  | returns status 2 | `nonzero_padding` | a set bit in the alignment padding: `third_party/serialize.py/conformance/string.txt:137`, `end.txt:14` |
  | returns status 3 | `trailing_data` | a whole byte left after the payload: `third_party/serialize.py/conformance/end.txt:11,39` |
  | returns status 4 | `value_out_of_range` | a read length above `max`: `third_party/serialize.py/conformance/string.txt:121` |
  | returns status 5 | `invalid_value` | a write of a payload longer than `max`: `docs/SPEC.md` §5.1 line 2645 (row 10's write-side name, chosen here for row 4) |
  | returns status 6 | `embedded_nul` | a `0x00` among a string's used bytes: `third_party/serialize.py/conformance/string.txt:167` |
  | returns status 7 | `invalid_utf8` | a string's used bytes are not well-formed UTF-8: `third_party/serialize.py/conformance/string.txt:212` |

  - `p06_decode`: ok is `(0, payload, bits)`, `bits` the logical bit count (length bits, padding and payload: `8 * raw.length` for an accepted packet). In this order: `1` when the length bits run past the end; `4` when the length is above `max`; `2` for nonzero padding; `1` for a payload past the end; for a string `6`, then `7`, over the used bytes; `3` when a byte is left after the payload.
  - `p06_encode`: ok is `(0, packet_bytes, bits)`. In this order: `5` when `payload.length > max`; for a string `6`, then `7`.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

PUBLIC TEXT. Technical description only: the constructs this slot names, their wire encoding, the oracle corpus, the named refusals, and the negative control. No process, no tooling, no people; list the edited files in PATHS.

REPORT. List the edited files in PATHS, state that `DONE-WHEN` is green (the corpus accepted exactly, the refusals refused and the negative control red where the brief says), and confirm the foundation suite (`-skip TestSlot_`) is still green.
