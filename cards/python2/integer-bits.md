---
language: python2
feature: integer bits
slot: p02-int-bits
base: 711a162d8021ad1486f554f8e95c0af52dabac31
revision: 2
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-00a0f2f9-1485-44c8-89f4-89824af2bf2d
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 6e3908fe4ba81f7dcec517c7950083b887ad156b5243f164e3eeb6d798c7fcc9
---
tier: pro
BASE: 711a162d8021ad1486f554f8e95c0af52dabac31
PATHS: internal/codegen/python2/slot_p02-int-bits.go, internal/codegen/python2/runtime/slot_p02-int-bits.py, internal/codegen/python2/slot_p02-int-bits_test.go, compiler/carries_python2_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P02IntBits(|NegativeControl)$" ./internal/codegen/python2/
DONE-WHEN: go test -tags schema_leg_python2 -v -count=1 -run "^TestSlot_Python2_P02IntBits(|NegativeControl)$" ./internal/codegen/python2/
TAGS: lang=python2 slot=p02-int-bits surface=packet wave=secondary base_sha=711a162d8021ad1486f554f8e95c0af52dabac31

# python2-p02-int-bits

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `python2` target is a Go generator under `internal/codegen/python2` (behind the build tag `schema_leg_python2`) with pre-wired slot stubs. This card fills the `p02-int-bits` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `bits(N)` and bare `intN`/`uintN` rows) and §4.6, and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.4 (`WRITE_SCALAR`) and §3 (`END`); the oracle rules are §6.

- `bits(N)`: `PUT_VALUE(value, N)` with N in [1, 64]; a group wider than 32 bits goes low 32 bits first, then the high remainder.
- Bare `uintN` (N in 8/16/32/64): exactly N raw bits. A bare signed `intN` is cast to the same-width unsigned first (sign extension corrupts the stream). A field whose range is the whole storage type (`uint32 | min = 0, max = 4294967295`) also costs exactly its width in raw bits.
- Bits pack LSB-first: bit `i` of the stream lives in byte `i/8` at bit position `i%8`; fields follow each other in declaration order with no padding.
- The primitive width is [1, 32]; exhaustion mid-field refuses (`bits_read + n <= 8 * num_bytes` is checked before the read).
- A write refuses a value that does not fit its declared width (`value < 0` or `value >= 2^N`); it never truncates.
- A whole packet ends per §3 (`END`): its length is exactly `ceil(total_bits / 8)` bytes, the final byte's unused high bits must be zero and no whole byte may follow the last field.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/python2/python2.go` (a shared file, outside PATHS) refuses every `bits`, signed or ranged field in `refuseField`, and the slot hook takes no `ir.Unit`, so this card cannot make `schema generate --lang python2` emit a `bits(N)` field. Do not try, and do not edit `python2.go`. The generated `write_<name>`/`read_<name>` API that `docs/PORT-PYTHON2.md` describes is therefore not part of this card. `Generate` does copy every `runtime/slot_*.py` file into each emitted unit beside `_schema_runtime.py`, so the runtime file is what this card delivers.

## THE TASK

- `internal/codegen/python2/runtime/slot_p02-int-bits.py`: the int-bits codec, with the trial functions below. The referee loads this one file by path (`importlib` `SourceFileLoader`) with nothing beside it, so it must use the Python standard library only and must not import `_schema_runtime`. It must also still run cleanly as a script (`TestRuntimeSlotStubs` in `runtime_stubs_test.go` runs every slot file with `python3 <file>` and requires exactly 36 slot files, so add no new file under `runtime/`). You may add helpers that take a `PacketReader`/`PacketWriter` object passed in by the caller (in `internal/codegen/python2/runtime.py`: `PacketReader` has `get_bits(n)`, `get_value(n)`, `end()` and the property `bits_read`; `PacketWriter` has `put_bits(value, n)`, `put_value(value, n)`, `finish()` and the property `bits_written`) as long as the file does not import that module. `PacketWriter.put_bits`/`put_value` mask the value to `n` bits and do not check it, so the width check above is yours to make before any write. `PacketWriter(max_bytes)` takes a required `max_bytes` that must be a non-negative multiple of 8 (a write past `8 * max_bytes` bits raises `InvalidValue`), and `finish()` returns the bytes trimmed to `ceil(bits_written / 8)`. `PacketReader(data, num_bytes)` documents that `data` extends at least 8 slack bytes past `num_bytes` (append `b"\x00" * 8`); `num_bytes` is the packet length.
- `internal/codegen/python2/slot_p02-int-bits.go` registers `Slot{Name: "p02-int-bits", Hook: func() error}`. Nothing calls a slot hook at this base, so return `nil` from it (the slot is implemented by its runtime); keep the `registerSlot` call.
- `compiler/carries_python2_p02-int-bits.go`: leave it without a registration (it is a `package compiler` file with only its build tag). Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/python2/slot_p02-int-bits_test.go`: replace both failing stubs. Use `python2run(t, files, main)` from `foundation_test.go` with `files` holding `_schema_runtime.py` (`runtimeFile()` returns that map entry; `Runtime()` returns the bare bytes), this slot's runtime file (read it from `slotRuntimeSources()["slot_p02-int-bits.py"]`) and the fixtures (read them with `readWire(t, "probebits.bin")` and so on, or `os.ReadFile(wirePath(...))`). The file name has a hyphen, so `main.py` must load it with `importlib.machinery.SourceFileLoader`, not `import`. `python2run` fails the test on a nonzero exit, so print a marker and assert it in Go.

The two tests are `TestSlot_Python2_P02IntBits` and `TestSlot_Python2_P02IntBitsNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Read every `.bin` and `.bits` file from the repository at test time; never hard-code fixture bytes in the runtime or the test.

- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the `ProbeBits` type of `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, `sensor uint32 | min = 0, max = 4294967295` and `nonce uint64 | min = 0, max = 18446744073709551615`. The two full-range fields cost 32 and 64 raw bits, so the field widths are 9, 33, 64, 32, 64. Decoding gives small=511, boundary=8589934591, wide=18364758544493064720 (`0xFEDCBA9876543210`), sensor=4294967295, nonce=18446744073709551615, and writing those values reproduces the 26 bytes and 202 bits.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema). Decoding it must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values must reproduce the 20 bytes.

Assert every field value, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Python2_P02IntBits` must also prove these refusals through the same codec:
- a truncated final byte: `probebits.bin` without its last byte refuses as `past_end`;
- nonzero padding: `probebits.bin` with bit 7 of its last byte set refuses as `nonzero_padding` (202 bits leave six unused high bits);
- a trailing whole byte: `probebits.bin` plus one `00` byte refuses as `trailing_data`;
- a write of a value that does not fit its declared width refuses as `value_out_of_range`: 512 for `bits(9)`, 8589934592 (2^33) for `bits(33)`, and -1 for any field.

`TestSlot_Python2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, and require the read of that copy to refuse (reading past the end), while the unmodified copy read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the spec's own token, as the conformance corpus at BASE spells it. This card uses `value_out_of_range` for the write side too (a value off its declared width):
- `past_end` (reading past the packet end; `third_party/serialize.py/conformance/end.txt:153`, `bits.txt:154`)
- `nonzero_padding` (nonzero unused bits in the final byte or in alignment padding; `end.txt:66`, `align.txt:86`)
- `trailing_data` (a whole byte left after the object; `end.txt:39`)
- `value_out_of_range` (`compressed_float.txt:110`)

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)
The referee runs `python3 -B driver.py <path to slot_p02-int-bits.py> ...` under Python 3.11 or newer, one request per process, and calls two module-level functions:
- `decode(widths: list[int], raw_bytes: bytes)` returns `("ok", values, total_bits)` where `values` is a `list` of unsigned `int`s, one per width, in order, and `total_bits` is `sum(widths)`; or a one-element tuple holding the matching wire token: `past_end` if the input is shorter than the packet, `trailing_data` if it is longer, `nonzero_padding` if the unused high bits of the final byte are not zero (e.g. `("past_end",)`).
- `encode(widths: list[int], values: list[int])` returns `("ok", lowercase_hex_str, total_bits)` with the whole packet (`(total_bits + 7) // 8` bytes, zero padding); or `("value_out_of_range",)` if any value is negative or `>= 2 ** width` for its width (values above 2^64 - 1 arrive as plain Python `int`s and must refuse here).
Each width is in [1, 64]. Return exactly these tuples (Python `int`, never `bool`) and never raise: an exception, a missing function or any other return shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the int-bits codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
