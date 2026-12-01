---
language: lua2
feature: strings and bytes
slot: p06-strings-bytes
base: e44817ab4e08228cb2e42533e71db74a309d5bb7
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-403a3a9c-b068-4614-ba8a-a99f2cae585d
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e44817ab4e08228cb2e42533e71db74a309d5bb7
PATHS: internal/codegen/lua2/slot_p06-strings-bytes.go, internal/codegen/lua2/runtime/slot_p06-strings-bytes.lua, internal/codegen/lua2/slot_p06-strings-bytes_test.go, compiler/carries_lua2_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/lua2/
DONE-WHEN: go test -tags schema_leg_lua2 -v -count=1 -run "^TestSlot_Lua2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/lua2/
TAGS: lang=lua2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=e44817ab4e08228cb2e42533e71db74a309d5bb7

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above. The `lua2` target is the clean-room Lua 5.4 target of the schema compiler, gated behind the build tag `schema_leg_lua2` in package `internal/codegen/lua2` (docs/PORT-LUA2.md). The foundation carries `bool` and bare `int8..int64`/`uint8..uint64` on the packet wire and the Form-1 and fixed table frames; every slot is pre-wired as a stub. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/lua2/slot_p06-strings-bytes.go` only calls `registerSlot("p06-strings-bytes")`. `Generate` (in the shared `internal/codegen/lua2/lua2.go`, outside PATHS) refuses every `string(N)`/`bytes(N)` field in `classifyScalar` ("uses an unported construct"), and a slot hook cannot change that. This card therefore does not reach `Generate`: keep the registration, and change the Go file only if your test needs an unexported helper there.
- `internal/codegen/lua2/runtime/slot_p06-strings-bytes.lua` is a three-line comment stub. It is used in two ways, and must work in both:
  1. `buildRuntime()` (`internal/codegen/lua2/runtime.go`) splices every `runtime/*.lua` file, in file-name order, verbatim into the generated `schema_lua2_runtime.lua`, just before that module's final `return M`, all in the one chunk of that module. There `M` is the runtime module table, and `M.refuse(reason)`, `M.invalid(reason)`, `M.BitWriter`, `M.BitReader` and `M.utf8Ok(s, len)` are in scope (see `runtimeLua` in runtime.go): `w:putBits(v, n)` (n in 1..32), `w:putValue(v, n)`, `r:getBits(n)`, `r:getValue(n)`, `w:align()`, `r:align()` (refuses nonzero padding), `r.bits_read`, `r.num_bytes`, `w.bits_written`, `w:flush()`, `w:bytes()` and `r:finish()`. A refusal raised by `M.refuse` is a Lua error whose value is a table `{ class = M.Refused, reason = ... }`. A global function the slot file defines becomes a global of the Lua state that `require`s the runtime.
  2. The trial driver loads the same file on its own (see the contract below), where none of those runtime locals exist.
  So the file must be self-contained at top level: it may use runtime helpers only inside `if M ~= nil then ... end`, and it must not break the spliced runtime. Use `p06_`-prefixed names for everything it defines at top level (other slots' files share that chunk and that global namespace; a solved p03 file defines the globals `encode`/`decode`; at this base it is still a comment stub). The foundation suite (`go test -tags schema_leg_lua2 -skip TestSlot_ ./internal/codegen/lua2/`) must stay green.
- `compiler/carries_lua2_p06-strings-bytes.go` stays as it is. No carry key in `compiler/carries.go` names a bounded packet `string(N)`/`bytes(N)` (`unbounded-text` is the table rule for text without a bound).
- `internal/codegen/lua2/foundation_test.go` (same package and build tag) already provides `lua2run(t, dir)` (runs `lua driver.lua` in `dir` and fails the test on any Lua error), `repoPath(t, rel)`, `readHexFile(t, rel)` (lowercase hex of a repository file) and `readBitsFile(t, rel)`. `runtimeStubs` (runtime.go) embeds `runtime/*.lua`. In Lua, `rt.hex(s)` and `rt.toHex(b)` convert between hex and byte strings.

## THE STANDARD

- docs/SPEC.md §4.3, §5; docs/PACKET-WIRE-ALGORITHM.md §1.2 (ALIGN), §1.3 (PUT_BYTES/GET_BYTES), §2.1 (bits_required), §2.4 (`string(N)`/`bytes(N)` row), §3.3 (`string(N)`/`bytes(N)` rows), §3.6 (string content), §5 (trust).
- `string(N)` / `bytes(N)`: the length as `PUT_RANGED(length, 0, N)` (`bits_required(0, N)` bits, the bit length of N; zero bits when N = 0), then `PUT_BYTES`: ALIGN to the next byte boundary with zero bits, then the used bytes. Length 0 still aligns.
- Read: a length above N refuses (reject, never clamp); nonzero align padding refuses; a payload past the end refuses. For `string`, then the interior-null check over the used bytes (any `0x00`), then strict UTF-8 over the used bytes (Unicode Table 3-7: overlongs, surrogates, code points above U+10FFFF, truncated sequences, bare continuations, `0xF5..0xFF` all refuse). `bytes(N)` carries neither text check. Only the used bytes are checked, never a tail.
- Write: a payload longer than N refuses; for `string`, interior `0x00` then ill-formed UTF-8 refuse (Lua refuses in every build). `bytes` has no text check.
- Write the UTF-8 check against Table 3-7 yourself (the standalone file cannot see `M.utf8Ok`, which exists only inside the spliced runtime) and make sure it refuses every `invalid_utf8` vector of `string.txt`.
- Do not hardcode fixture bytes in the runtime or the test: read every golden and every corpus file at test time.

## THE TASK

Corpus (all present at BASE):

- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the `Chat` type of `examples/Wire.schema`: `text string(MaxChatLength)`, with `const MaxChatLength = 256` (`examples/Constants.schema`). So: a 9-bit length (11), 7 zero padding bits, then the 11 bytes of the text `wire parity`.
- `third_party/serialize.py/conformance/string.txt` and `bytes.txt` (docs/PACKET-WIRE-ALGORITHM.md §6 row 4). Records are separated by blank lines; `#` lines are comments. Each record is one line per key, the key first, then a space: `operation string`, `name string-golden`, `param buffer_size = 16`, `bytes 06 67 6F 6C 64 65 6E` (space-separated uppercase hex pairs; just `bytes` when the stream is empty), then either `expect value = HEX PAIRS` (possibly empty) plus `consumed N` (bits read), or `expect refused REASON`; `writer canonical` marks a record whose `bytes` a writer must reproduce. In `string.txt`, `param buffer_size = B` is classic serialize's buffer size: the field is `string(B - 1)` (length range [0, B-1]), and each record is a whole stream holding just that field. In `bytes.txt` (the aligned byte primitive, not a length-prefixed field), the reader first reads `param preceding_bits = P` bits and discards them, then performs `GET_BYTES` of `param count = C` bytes (align, then C bytes); `consumed` counts both, and a canonical writer writes the P bits it read, then `PUT_BYTES`. The corpus reasons are this card's tokens (below): `value_out_of_range`, `embedded_nul`, `invalid_utf8`, `nonzero_padding`, `past_end`.

Tests, in `internal/codegen/lua2/slot_p06-strings-bytes_test.go` (each writes three files into `t.TempDir()` and then calls `lua2run`: the one file `Generate(&ir.Unit{Package: "p06"})` returns, the runtime, under its map key `schema_lua2_runtime.lua`; the slot file, read from `repoPath(t, "internal/codegen/lua2/runtime/slot_p06-strings-bytes.lua")` and written as `slot_p06-strings-bytes.lua`; and a `driver.lua` the test writes itself; the driver sets `package.path = "./?.lua;" .. package.path`, `require`s `schema_lua2_runtime`, and loads the slot file on its own with `loadfile(path, "t", env)` exactly as the referee does):

- `TestSlot_Lua2_P06StringsBytes`:
  - `chat.bin`: `p06_decode("string", 256, raw)` gives the payload `wire parity` and the `.bits` count; `p06_encode("string", 256, "wire parity")` reproduces the file's bytes (lowercase hex) and bit count.
  - Every `string.txt` record through `p06_decode("string", B - 1, bytes)`: an accepted record gives its `expect value` payload with `bits` equal to `consumed`, and a `writer canonical` record's payload encodes (`p06_encode`) back to its `bytes`; a refused record gives its own reason.
  - Every `bytes.txt` record with your aligned byte read and write over `M.BitReader` / `M.BitWriter` in the spliced runtime: an accepted record yields its `expect value` with `bits_read` equal to `consumed`, a `writer canonical` record is reproduced byte for byte, and a refused record refuses.
  - Refusals: with N = 8, `string` decode of `03 61 00 62` and encode of `61 00 62` refuse as `embedded_nul`; decode of `02 c0 af` and encode of `c0 af` refuse as `invalid_utf8`; decode of a length-9 field (`09` followed by nine bytes) refuses as `value_out_of_range` and encode of nine bytes as `invalid_value`, for `string` and for `bytes`. The same `61 00 62` and `c0 af` payloads are accepted under `bytes`.
- `TestSlot_Lua2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, set one used payload byte of the copy (for example file offset 4, the third byte of the text) to `0x00`, and require `p06_decode("string", 256, copy)` to refuse with `"embedded_nul"`. Removing the interior-null check must turn this test red.

## REFUSAL TOKENS

Every refusal this card's public functions return is a lowercase string. The referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`, cited below; verify with `grep -nw` at BASE); docs/PACKET-WIRE-ALGORITHM.md says only REFUSE and docs/SPEC.md §5.1 rows 2, 4 and 8 say only "refused". SPEC §5.1 row 10's recommended read-side `out_of_range` is not what the referee accepts. For a write, this card's contract uses `invalid_value`, SPEC §5.1 row 10's write-side name for an off-range compressed or ranged float (docs/SPEC.md line 2645), for a payload longer than N; the spec does not itself name a reason for a string or bytes length.

| token | when | where at BASE |
|---|---|---|
| `past_end` | read: the input ends inside the length field, or the payload runs past the end | `third_party/serialize.py/conformance/string.txt` line 145 (`expect refused past_end`) |
| `nonzero_padding` | read: nonzero align padding after the length | `third_party/serialize.py/conformance/end.txt` lines 13-14; `third_party/serialize.py/conformance/string.txt` line 137, `bytes.txt` line 53 |
| `trailing_data` | read: a whole byte or more left after the packet | `third_party/serialize.py/conformance/end.txt` line 11 |
| `value_out_of_range` | read: a length above N | `third_party/serialize.py/conformance/string.txt` line 121 (`expect refused value_out_of_range`) |
| `invalid_value` | write: a payload longer than N | docs/SPEC.md §5.1 line 2645 (row 10's write-side name; this contract's choice for this case) |
| `embedded_nul` | read and write, `string` only: a `0x00` among the used bytes | `third_party/serialize.py/conformance/string.txt` line 167 (`expect refused embedded_nul`) |
| `invalid_utf8` | read and write, `string` only: used bytes that are not well-formed UTF-8 | `third_party/serialize.py/conformance/string.txt` line 212 (`expect refused invalid_utf8`) |

The foundation's `M.BitReader` (runtime.go) refuses with its own message strings (`"exhausted"`, `"nonzero padding"`, `"trailing bytes"`, `"nonzero tail padding"`), raised as a Lua error whose value is `{ class = M.Refused, reason = ... }` (`M.refuse(reason)`; `M.invalid(reason)` raises `{ class = M.InvalidValue, reason = ... }` for a write, runtime.go lines 83-88). A test that reads over `M.BitReader` asserts that a refusal happened (`pcall` fails with `class == M.Refused`); the public functions below must return the tokens above, not those messages.

## TRIAL DRIVER CONTRACT (PUBLIC LUA CALL SURFACE).
- The referee copies `internal/codegen/lua2/runtime/slot_p06-strings-bytes.lua` alone into an empty directory. It loads the file with `loadfile(path, "t", env)` under `lua-5.4.8`, where `env` falls back to `_G`, runs the chunk, and calls `env.p06_decode` and `env.p06_encode`. Define them as global chunk functions (`function p06_decode(...)`, not `local`); no other file is present. A Lua error raised by either function fails the case. `layout` is `"string"` or `"bytes"`, `max` is N (a non-negative integer), and `raw`/`payload` are binary Lua strings.
  - Refusal return shape: on any refusal, both `p06_decode` and `p06_encode` return a single string value — the refusal token itself (for example `return "past_end"`, with no second return value and never raising a Lua error).
  - `p06_decode(layout, max, raw)`: `raw` is a whole packet holding one `string(N)`/`bytes(N)` field. Returns `"ok", payload, bits` (`payload` the used bytes as a binary string, `bits` the field's bits: length, padding and payload, `8 * #raw` on success), or returns the single refusal token string, checked in this order: `"past_end"` (input ends inside the length field), `"value_out_of_range"` (length above N), `"nonzero_padding"` (nonzero align padding), `"past_end"` (payload past the end), then for `string` only `"embedded_nul"`, then `"invalid_utf8"`, then `"trailing_data"` for the packet end (any byte after the payload).
  - `p06_encode(layout, max, payload)`: returns `"ok", lowercase_hex_str, bits` (`bits` = length bits + padding + 8 * #payload, always a multiple of 8), or returns the single refusal token string, in this order: `"invalid_value"` (`#payload > max`), then for `string` only `"embedded_nul"`, then `"invalid_utf8"`.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Technical description only. Strings and byte blocks: string(N)/bytes(N) as a ranged length then ALIGNed bytes, with strings refused on interior nulls and non-conforming UTF-8 and bytes carrying neither check.

## REPORT

List the edited files in PATHS, the DONE-WHEN output and exit status, and confirm the foundation suite (`-skip TestSlot_`) is still green.
