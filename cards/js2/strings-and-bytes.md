---
language: js2
feature: strings and bytes
slot: p06-strings-bytes
base: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-d6b66a4d-5437-4d32-ba2d-7e7fe3ff2c8b
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 3096874ffc05f4fdf71ba0d43c465a8165e17b71
PATHS: internal/codegen/js2/slot_p06-strings-bytes.go, internal/codegen/js2/runtime/slot_p06-strings-bytes.mjs, internal/codegen/js2/slot_p06-strings-bytes_test.go, compiler/carries_js2_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/js2/
DONE-WHEN: go test -tags schema_leg_js2 -v -count=1 -run "^TestSlot_Js2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/js2/
TAGS: lang=js2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=3096874ffc05f4fdf71ba0d43c465a8165e17b71

# js2-p06-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `js2` target is a Go generator under `internal/codegen/js2` (behind the build tag `schema_leg_js2`) with pre-wired slot stubs. This card fills the `p06-strings-bytes` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3, §4.7 and `docs/PACKET-WIRE-ALGORITHM.md` §1.2 (`ALIGN`), §1.3 (`BYTES`), §2.1 (`bits_required`), §2.4 (the `string(N)`/`bytes(N)` row), §3.2 (`GET_RANGED`), §3.3, §3.6 (`string(N)` content), §3 (`END`); the oracle rules are §6.

- `string(N)` and `bytes(N)` are the length as a ranged integer over `[0, N]` (`bits_required(0, N)` bits, the bit length of `N`, LSB-first), then `ALIGN` (zero bits up to the next byte boundary; a read refuses nonzero padding), then the `length` used bytes. Length 0 still aligns. On a one-field packet the payload therefore starts at byte `ceil(bits_required(0, N) / 8)`.
- A read refuses a length above `N` as `value_out_of_range` (`string.txt:121`; reject, never clamp). For `string` only, it then checks the used bytes for a `0x00` (`embedded_nul`, `string.txt:167`) and then for well-formed UTF-8 as `docs/SPEC.md` §4.7 lists it ("overlong forms, surrogates encoded in UTF-8, code points above `10FFFF`, truncated sequences and the bytes `0xFE` and `0xFF` all fail"; a bare continuation byte fails too, `docs/PACKET-WIRE-ALGORITHM.md` §3.6) (`invalid_utf8`, `string.txt:212`). `bytes` has neither check.
- A write refuses a payload longer than `N` as `value_out_of_range`: `value_out_of_range` (the corpus's token for a value off its declared range, e.g. `string.txt:121`, `compressed_float.txt:110`) is this card's contract name for that refusal in both directions, read and write; `docs/SPEC.md` §5.1 says only "refused" for it, and row 10's recommended `out_of_range`/`invalid_value` (for compressed and ranged floats) are not what the referee accepts. It also refuses, for `string`, a payload with a `0x00` (`embedded_nul`) or ill-formed UTF-8 (`invalid_utf8`), in every build.
- The referee scores the conformance corpus's refusal tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` §3 (`END`, `GET_BITS`) says only `REFUSE` and names none: `past_end` (a read past the packet end, `bits.txt:154`), `trailing_data` (a whole byte left after the object, `end.txt:11`) and `nonzero_padding` (a set unused bit in the final byte, `end.txt:14`, or nonzero alignment padding, `string.txt:137`).
- A whole packet ends per §3 (`END`): the final byte's unused high bits must be zero and no whole byte may follow the last field. The logical bit count includes the alignment.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/js2/js2.go` (a shared file, outside PATHS) emits only `bool` and bare unsigned `uint8`..`uint64` packet fields; `classifyField` refuses every `string`/`bytes` field, so this card cannot make `schema generate --lang js2` emit one. Do not try, and do not edit `js2.go`. The runtime module is what this card delivers.

## THE TASK

- `internal/codegen/js2/runtime/slot_p06-strings-bytes.mjs`: an ES module exporting the trial functions below. Two consumers load it differently, and it must work for both: the referee imports this one file by itself (no `runtime.mjs` beside it), so it must not import anything (write your own bit cursor and UTF-8 check in this file); and `RuntimeSource()` (`runtime.go`) appends every `runtime/slot_*.mjs` verbatim to `runtime.mjs`, so its top-level names must not collide with `runtime.mjs`'s (`Refused`, `InvalidValue`, `BitWriter`, `BitReader`, `LEB128_MAX_BYTES`, `FNV_OFFSET`, `FNV_PRIME`, `ID_TABLE_MAX`, the exported helpers such as `wellFormedUtf8`/`hasZeroByte`) or with another slot's: prefix every top-level name with `p06` (another slot may export `encode`/`decode`). Keep the existing `js2SlotP06StringsBytes` export or replace it, but do not leave it claiming `implemented: false`.
- `internal/codegen/js2/slot_p06-strings-bytes.go` declares `var slotP06StringsBytes = slotHook("p06-strings-bytes")`, a named marker that `slots.go`'s `slots` list references. It is not a function and nothing calls it with a unit; keep the identifier and its type unchanged (you may leave the file as it is).
- `compiler/carries_js2_p06-strings-bytes.go`: leave it without a registration. No carry key names packet text (the keys are the `carry*` constants in `compiler/carries.go`; `unbounded-text`, `text-list` and `text-list-total` are table rules of `docs/SPEC-TABLES.md` §2.13 and §2.13.1, which this slot does not own), and registering one would claim a construct this card does not carry.
- `internal/codegen/js2/slot_p06-strings-bytes_test.go`: replace both failing stubs. Use `js2run(t, files, "main.mjs", args...)` from `foundation_test.go`; it writes `RuntimeSource()` as `runtime.mjs`, so `main.mjs` imports this slot's exports from `"./runtime.mjs"`, and it returns node's combined output. Read fixtures with `fixtureHex`/`fixtureBits` (paths relative to the repository root, e.g. `testdata/wire/chat.bin`) and pass them to `main.mjs` as arguments; assert the output in Go. `fixtureHex` only reads repository paths: read a `t.TempDir()` copy with `os.ReadFile` and `hex.EncodeToString`. `js2run` calls `t.Fatalf` when node exits nonzero and returns stdout and stderr merged: print every verdict, refusals included, on stdout with exit 0, and keep `main.mjs`'s stderr quiet. How `main.mjs` receives its inputs and prints its results is yours to choose.

The two tests are `TestSlot_Js2_P06StringsBytes` and `TestSlot_Js2_P06StringsBytesNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the golden of the `Chat` type in `examples/Wire.schema`: `text string(MaxChatLength)`, with `MaxChatLength = 256` (`examples/Constants.schema`), so the length is 9 bits, then 7 bits of alignment, then the payload. Decoding it as `string` with `N = 256` must give the 11-byte payload `wire parity` (hex `7769726520706172697479`) and 104 bits; encoding that payload must reproduce the 13 bytes. Assert the payload, the bit count and the bytes; read the `.bin` and `.bits` files at test time and do not hard-code them in the implementation.

Single-field worked examples (`packet` is the whole packet, lowercase hex):

| layout | N | payload | bits | packet |
|---|---|---|---|---|
| string | 15 | `676f6c64656e` (`golden`) | 56 | `06676f6c64656e` |
| string | 15 | (empty) | 8 | `00` |
| string | 7 | `74657374` (`test`) | 40 | `0474657374` |
| string | 15 | `c280` (U+0080) | 24 | `02c280` |
| bytes | 255 | `00ff` | 24 | `0200ff` |
| bytes | 2000 | `00` | 24 | `010000` |

The `third_party/serialize.py/conformance/string.txt` records are the classic twins of this rule (its `buffer_size` B is `string(B - 1)` here); they are optional extra vectors.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Js2_P06StringsBytes` must also prove these refusals through the same codec (decode unless marked):
- `value_out_of_range`: `string` with `N = 9`, packet `0a` (length 10) on decode; encode of a 10-byte payload with `N = 9`, as `string` and as `bytes`;
- `embedded_nul`: `string` `N = 15`, packet `03610062`; encode of payload `610062`;
- `invalid_utf8`: `string` `N = 15`, packets `02c1af` (overlong) and `04f4908080` (above U+10FFFF); encode of payload `c1af`;
- `bytes` accepts what `string` refuses: `bytes` `N = 15`, packet `03610062` decodes to payload `610062`;
- `nonzero_padding`: `string` `N = 15` packet `f141` (nonzero alignment padding); `past_end`: `06676f6c` (payload truncated) and the empty packet (no length); `trailing_data`: `06676f6c64656e00`.

A decode checks in stream order: too few bits for the length is `past_end`; a length above `N` is `value_out_of_range`; nonzero alignment padding is `nonzero_padding`; too few bytes for the payload is `past_end`; then, for `string`, `embedded_nul` before `invalid_utf8`; then the end rule, `trailing_data` before `nonzero_padding`. An encode checks the length (`value_out_of_range`), then (for `string`) `embedded_nul` before `invalid_utf8`.

`TestSlot_Js2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, set the copy's first payload byte (byte 2) to `00`, and require the `string` read of that copy with `N = 256` to refuse with `embedded_nul`, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## TRIAL DRIVER CONTRACT (PUBLIC NODE ESM CALL SURFACE)
The referee runs `node driver.mjs <path to slot_p06-strings-bytes.mjs> ...` (Node v26), which imports the module and calls:
- `export function p06Decode(layout, max, bytes)` — `layout` is `"string"` or `"bytes"`; `max` is `N`, an integer `Number` (at least 1); `bytes` a `Uint8Array`, the whole packet. Returns `["ok", payload, bitsNumber]` (`payload` a `Uint8Array` of the used bytes, `bitsNumber` the logical bit count), or `[reason]` with `reason` one of `"value_out_of_range"`, `"embedded_nul"`, `"invalid_utf8"` (those two for `string` only), `"past_end"`, `"nonzero_padding"`, `"trailing_data"`.
- `export function p06Encode(layout, max, payload)` — `payload` a `Uint8Array`. Returns `["ok", lowercaseHexString, bitsNumber]` (the whole packet), or `[reason]` with `reason` one of `"value_out_of_range"`, `"embedded_nul"`, `"invalid_utf8"` (those two for `string` only).
Every count is a JS integer `Number`. Never throw: an exception or any other return shape is a failed case.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only: the string and bytes codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
