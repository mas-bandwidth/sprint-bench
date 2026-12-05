---
language: python2
feature: strings and bytes
slot: p06-strings-bytes
base: 711a162d8021ad1486f554f8e95c0af52dabac31
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-82e3e401-ae3f-4652-a709-c0abc637246d
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 99b28314f22a1879a28cd02a3815f48c0da5ef977db548a8b04a80beb1d2f642
---
tier: pro
BASE: 711a162d8021ad1486f554f8e95c0af52dabac31
PATHS: internal/codegen/python2/slot_p06-strings-bytes.go, internal/codegen/python2/runtime/slot_p06-strings-bytes.py, internal/codegen/python2/slot_p06-strings-bytes_test.go, compiler/carries_python2_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/python2/
DONE-WHEN: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/python2/
TAGS: lang=python2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=711a162d8021ad1486f554f8e95c0af52dabac31

# python2-p06-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `python2` target is a Go generator under `internal/codegen/python2` (behind the build tag `schema_leg_python2`) with pre-wired slot stubs. This card fills the `p06-strings-bytes` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (length prefixes) and §5, and `docs/PACKET-WIRE-ALGORITHM.md` §1.2 (`ALIGN`), §1.3 (`BYTES`), §2.1 (`bits_required`), §2.4 (the `string(N)`/`bytes(N)` row), §3.3, §3.6 (`string(N)` content) and §3 (`END`); the oracle rules are §6.

- `string(N)`/`bytes(N)`: `PUT_RANGED(length, 0, N)` (the length in `bits_required(0, N)` bits, LSB-first), then `PUT_BYTES`, which aligns to the next byte boundary with zero bits and then copies the used bytes. Length 0 still aligns.
- Read: `length := GET_RANGED(r, 0, N)`; a length above N refuses (`value_out_of_range`). Then the alignment padding must be zero (else `nonzero_padding`), and the payload must be present (else `past_end`).
- `string` only, over the used bytes: first the interior-null check (any `0x00` refuses, `embedded_nul`), then UTF-8 well-formedness under Unicode Table 3-7 (overlong forms, encoded surrogates, code points above U+10FFFF, truncated sequences, bare continuations, `0xFE`/`0xFF` refuse, `invalid_utf8`). `bytes` has neither check.
- Write refuses a payload longer than N (`value_out_of_range`) and, for `string`, an interior `0x00` (`embedded_nul`) or ill-formed UTF-8 (`invalid_utf8`), in that order.
- A whole packet ends per §3 (`END`): no whole byte may follow the payload (`trailing_data`). The logical bit count is the length prefix plus its alignment padding plus `8 * length`; after the align it is always a whole number of bytes.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/python2/python2.go` (a shared file, outside PATHS) refuses every `string`/`bytes` field in `refuseField`, and the slot hook takes no `ir.Unit`, so this card cannot make `schema generate --lang python2` emit a string field. Do not try, and do not edit `python2.go`. The generated `write_<name>`/`read_<name>` API that `docs/PORT-PYTHON2.md` describes is therefore not part of this card. `Generate` does copy every `runtime/slot_*.py` file into each emitted unit beside `_schema_runtime.py`, so the runtime file is what this card delivers. The foundation's `validate_utf8` in `internal/codegen/python2/runtime.py` implements Table 3-7; the slot file may not import it (see below), so it carries its own check (Python's strict `bytes.decode("utf-8")` refuses exactly the Table 3-7 ill-formed sequences).

## THE TASK

- `internal/codegen/python2/runtime/slot_p06-strings-bytes.py`: the string/bytes codec, with the trial functions below. The referee loads this one file by path (`importlib` `SourceFileLoader`) with nothing beside it, so it must use the Python standard library only and must not import `_schema_runtime`. It must also still run cleanly as a script (`TestRuntimeSlotStubs` in `runtime_stubs_test.go` runs every slot file with `python3 <file>` and requires exactly 36 slot files, so add no new file under `runtime/`).
- `internal/codegen/python2/slot_p06-strings-bytes.go` registers `Slot{Name: "p06-strings-bytes", Hook: func() error}`. Nothing calls a slot hook at this base, so return `nil` from it (the slot is implemented by its runtime); keep the `registerSlot` call.
- `compiler/carries_python2_p06-strings-bytes.go`: leave it without a registration (it is a `package compiler` file with only its build tag). Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/python2/slot_p06-strings-bytes_test.go`: replace both failing stubs. Use `python2run(t, files, main)` from `foundation_test.go` with `files` holding `_schema_runtime.py` (`runtimeFile()` or `Runtime()`), this slot's runtime file (read it from `slotRuntimeSources()["slot_p06-strings-bytes.py"]`) and the fixtures. `readWire(t, "chat.bin")` reads under `testdata/wire/`; read the corpus with `os.ReadFile(filepath.Join("..", "..", "..", "third_party", "serialize.py", "conformance", "string.txt"))` (the test runs in `internal/codegen/python2`). The runtime file name has a hyphen, so `main.py` must load it with `importlib.machinery.SourceFileLoader`, not `import`. `python2run` fails the test on a nonzero exit, so print a marker and assert it in Go.

The two tests are `TestSlot_Python2_P06StringsBytes` and `TestSlot_Python2_P06StringsBytesNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Read every fixture from the repository at test time; never hard-code fixture bytes in the runtime or the test.

- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the `Chat` type of `examples/Wire.schema`: `text string(MaxChatLength)`, with `MaxChatLength = 256` in `examples/Constants.schema`, so the length prefix is 9 bits, then 7 bits of alignment, then the payload. It decodes to the 11-byte text `wire parity` (104 bits), and encoding that text reproduces the 13 bytes. Assert the payload, the bit count and the bytes.
- `third_party/serialize.py/conformance/string.txt` (`docs/PACKET-WIRE-ALGORITHM.md` §6 row 4). Records are separated by blank lines; `#` lines are comments; each record has `operation string`, `name`, `param buffer_size = <B>`, `bytes` (space-separated uppercase hex pairs, possibly empty), then `expect value = <payload hex pairs>` (possibly empty) with an optional `consumed <bits>`, or `expect refused <reason>`. A classic `buffer_size` B is the schema's `string(N)` with N = B - 1 (the length range is [0, B - 1]). Run every record as a whole packet: an accepted record must decode to exactly that payload (and consumed count, when given) and re-encode to the same bytes; a refused record must refuse, with the record's own token (`embedded_nul`, `invalid_utf8`, `value_out_of_range`, `nonzero_padding`, `past_end`). Do not use `bytes.txt`: its `operation bytes` records exercise the raw byte primitive after `preceding_bits` of other data, not a `bytes(N)` field.
- `bytes(N)`, from the `Block` type (`data bytes(MaxBlockSize)`, `MaxBlockSize = 2000`, an 11-bit length prefix then 5 bits of alignment): the payload `01 02 03` is the packet `0300010203` (40 bits), and the payload `00 ff` (a zero byte and a byte that is not UTF-8, both legal in `bytes`) is `020000ff` (32 bits). No fixture holds these; state them in the test.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Python2_P06StringsBytes` must also prove these refusals through the same codec (most are also `string.txt` records):
- an interior `0x00` in the used bytes of a `string` refuses as `embedded_nul` on decode and on encode;
- the overlong UTF-8 sequence `c0 af` in a `string` refuses as `invalid_utf8` on decode and on encode;
- a length one above N refuses as `value_out_of_range` on decode (for `string(9)` the packet `0a` followed by ten bytes) and on encode (a payload of N + 1 bytes);
- a packet with a whole byte after the payload refuses as `trailing_data`, and one whose payload is cut short as `past_end`.

`TestSlot_Python2_P06StringsBytesNegativeControl`: copy `chat.bin` into `t.TempDir()`, overwrite one byte of the used payload in the copy with `0x00`, and require the read of that copy to refuse as `embedded_nul`, while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the spec's own token, as the conformance corpus at BASE spells it. This card uses `value_out_of_range` for a length above N on both read and write:
- `past_end` (reading past the packet end; `third_party/serialize.py/conformance/end.txt:153`, `bits.txt:154`)
- `nonzero_padding` (nonzero unused bits in the final byte or in alignment padding; `end.txt:66`, `align.txt:86`)
- `trailing_data` (a whole byte left after the object; `end.txt:39`)
- `value_out_of_range` (`compressed_float.txt:110`)
- `embedded_nul` (`string.txt:167`)
- `invalid_utf8` (`string.txt:212`)

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)
The referee runs `python3 -B driver.py <path to slot_p06-strings-bytes.py> ...` under Python 3.11 or newer, one request per process, and calls two module-level functions. `layout` is `"string"` or `"bytes"`; `cap` is N (an `int`, at least 1).
- `decode(layout: str, cap: int, raw_bytes: bytes)` reads one whole packet and returns `("ok", payload_bytes, bits)` (`payload_bytes` a `bytes` object, `bits` the logical bit count), or a one-element refusal tuple: `("value_out_of_range",)`, `("embedded_nul",)`, `("invalid_utf8",)` (those two for `string` only), `("past_end",)` for a truncated packet, `("nonzero_padding",)` for nonzero alignment padding, or `("trailing_data",)` for a whole trailing byte.
- `encode(layout: str, cap: int, payload: bytes)` returns `("ok", lowercase_hex_str, bits)` with the whole packet, or `("value_out_of_range",)`, `("embedded_nul",)` or `("invalid_utf8",)` (those two for `string` only).
Return exactly these tuples (Python `int`, never `bool`) and never raise: an exception, a missing function or any other return shape is a failed case.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. This supersedes any range above that starts `max` at 1.
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only: the string and bytes codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
