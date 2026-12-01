---
language: goose2
feature: integer bits
slot: p02-int-bits
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-0cdc1f7a-65b6-47ea-92d5-62996cd10b70
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p02-int-bits.go, internal/codegen/goose2/runtime/slot_p02-int-bits.goose, internal/codegen/goose2/slot_p02-int-bits_test.go, compiler/carries_goose2_p02-int-bits.go
NEEDS: none
TEST: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P02IntBits(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=/opt/nova/sdk/goose-v2026.2/goose GOOSE_STDLIB=/opt/nova/sdk/goose-v2026.2/stdlib go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P02IntBits(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p02-int-bits surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p02-int-bits.go` only calls `registerSlot("p02-int-bits")`. The shared emitter `goose2.go` (outside PATHS) already emits packet `bool`, bare `uint8..uint64` and `bits(N)` fields over the core reader and writer (the foundation test `TestProbeBitsGolden` in `foundation_test.go` proves `ProbeBits`), and refuses every signed integer ("signed integers are not yet ported"). A slot hook cannot change that, so this card does not touch `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p02-int-bits.goose` is a comment-only stub. It is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no `import` line, no use of any other runtime declaration (`BitReader`, `get_value`, ...), and names that cannot collide with the core or with other slot files (prefix every declaration with `p02_`).
- Core runtime (goose2::), usable from tests: `bit_reader(data)`, `get_value(r, n) -> u64` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read`, `reader_end(r) -> bool` (packet end: trailing byte or nonzero padding is false), `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `w.bits_written`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p02-int-bits.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`), `mustContain(t, got, want)` and `emit(t, base, schemaText)` (compiles schema text and returns the emitted `.goose` files). The slot test at base is `package goose2` with the `//go:build schema_leg_goose2` tag; keep the tag and change its package clause to `goose2_test` to use them. The test runs in the package directory, so `os.ReadFile("runtime/slot_p02-int-bits.goose")` reads the slot file.

## THE STANDARD

Work only from the specification, never from an existing port. The port plan is `docs/PORT-GOOSE2.md`. This slot is governed by `docs/SPEC.md` §4.3, §4.6 and `docs/PACKET-WIRE-ALGORITHM.md` §1.1, §1.4, §2.4.

- `bits(N)`: PUT_VALUE(value, N), N in [1,64]; wider than 32 splits low-32 first. Bare `uintN` is exactly N raw bits the same way.
- The stream is LSB-first: bit `i` of the packet is bit `i % 8` of byte `i / 8`; fields are packed back to back in declaration order with no alignment.
- A packet is `ceil(total_bits / 8)` bytes. Read refuses a byte string that is too short (`past_end`), one with a whole byte too many (`trailing_data`), and a final byte whose unused high bits are not zero (`nonzero_padding`), checked in that order. Reject, never clamp.
- Write refuses a value that does not fit its declared width (`value >= 2^N` for N < 64): SPEC §5.1 row 2 says only "refused", and Goose is a refusal-in-every-build leg. This card's token for it is the corpus's `value_out_of_range` (table below).
- Never hardcode fixture bytes: the test reads the `.bin`/`.bits` fixtures from the workspace.

Refusals: the referee scores the conformance corpus's tokens (`third_party/serialize.py/conformance/*.txt`); `docs/PACKET-WIRE-ALGORITHM.md` writes a bare REFUSE and `docs/SPEC.md` §5.1 says only "refused" for these rows, and SPEC §5.1 row 10's recommended `out_of_range` is not what the referee accepts. This card uses `value_out_of_range` for both directions. The slot functions return an `i64` status; each code is exactly one token (the driver prints `refuse <token>`):

| code | token | when | spelled at BASE |
|---|---|---|---|
| `0` | (none) | accepted | |
| `1` | `past_end` | the read needs bits past the end of the input (too short, truncated) | `third_party/serialize.py/conformance/float.txt:170`, `string.txt:151` |
| `2` | `nonzero_padding` | a nonzero padding bit (unused high bits of the final byte, or ALIGN padding) | `third_party/serialize.py/conformance/end.txt:14` (header) and its records, `align.txt:86` |
| `3` | `trailing_data` | a whole byte or more left after the object | `third_party/serialize.py/conformance/end.txt:11` (header), `end.txt:39` |
| `4` | `value_out_of_range` | WRITE: a value that does not fit its width, `values.len != widths.len`; READ or WRITE: a width outside `1..64` | `third_party/serialize.py/conformance/int.txt` (`expect refused value_out_of_range`), `compressed_float.txt:110` |

## THE TASK

Corpus:

- `testdata/wire/probebits.bin` (`testdata/wire/probebits.bits` holds `202`) is the golden of `ProbeBits` in `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, `sensor uint32 | min = 0, max = 4294967295`, `nonce uint64 | min = 0, max = 18446744073709551615`. The two full-span ranged fields cost exactly 32 and 64 bits, so the width list is `[9, 33, 64, 32, 64]`.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema). Width list `[7, 13, 23, 3, 32, 11, 19, 48]`. Decoding it must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values must reproduce the 20 bytes.

Tests, in `internal/codegen/goose2/slot_p02-int-bits_test.go`:

- `TestSlot_Goose2_P02IntBits`:
  - Compile the slot file alone exactly as the trial driver does: pass its text as `p02.goose` beside a `main.goose` that starts with `import .p02;` and does not import `goose2` (the `probebits` cross-check below is a separate program that does import `goose2`), plus the fixtures (read with `embed_file`), and run it with `goose2run`. `goose2run` also writes `goose2.goose` into the directory, but a Goose program compiles only the files its root imports, so the slot file is compiled alone, as in the trial (an accidental use of a core name fails to compile). Also run `goose check p02.goose` on the slot file in an empty `t.TempDir()` with the binary `goose2run` uses (`GOOSE`, else `goose` on PATH, else `/opt/nova/sdk/goose-v2026.2/goose`) and require it to succeed.
  - `bench_bits.bin`: `p02_decode` gives the eight values above (assert each one, not only the bytes), `sum(widths)` (156) equals the `.bits` count, and `p02_encode` of those values returns the same bit count and byte-identical output.
  - `probebits.bin`: `p02_decode` succeeds with five values; `p02_encode` of them returns `202` bits (the `.bits` count) and the file's bytes. Cross-check the five values against the emitted codec: `emit(t, "ProbeBits", ...)` of the `ProbeBits` declaration above (a `package probe` schema, as `TestProbeBitsGolden` writes it) and `probe::probe_bits_read` over `goose2::bit_reader` give the same values.
  - Refusals from `p02_decode`: the fixture minus its last byte (`1`, `past_end`), the fixture plus one trailing zero byte (`3`, `trailing_data`), and `bench_bits.bin` with a nonzero padding bit (`2`, `nonzero_padding`; 156 bits leave 4 unused high bits in byte 19; set bit `0x80`). From `p02_encode` (`4`, `value_out_of_range`): a value `2^N` for a width N < 64 (for example `128` for `bits(7)`), and a width outside `1..64`.
- `TestSlot_Goose2_P02IntBitsNegativeControl`: copy `probebits.bin` into `t.TempDir()`, truncate the copy by one byte, and require `p02_decode` over it to report status `1` (`past_end`). Removing the length/exhaustion check must turn this test red.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p02-int-bits.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p02.goose`, and builds a driver that does `import .p02;` and calls these two functions unqualified, under `goose-v2026.2`. Define exactly:
  - `fn p02_decode(widths: i64[:], raw: u8[:], out: u64[>..]&) -> i64`
  - `fn p02_encode(widths: i64[:], values: u64[:], out: u8[>..]&) -> i64, i64`
- `widths` lists the field widths in declaration order (each in `1..64`). `p02_decode` reads the fields LSB-first from `raw`, appends one value per width to `out`, and returns `0`. With `need = (sum(widths) + 7) / 8` it returns, in this order: `4` (`value_out_of_range`) when a width is outside `1..64`; `1` (`past_end`) when `raw.len < need`; `3` (`trailing_data`) when `raw.len > need`; `2` (`nonzero_padding`) when a padding bit above the last field is nonzero. `p02_encode` returns `status, bits`: on success `0` and the total bit count, with exactly `(bits + 7) / 8` bytes appended to `out` (zero padding bits); it returns status `4` (`value_out_of_range`, appending nothing) when `values.len != widths.len`, a width is outside `1..64`, or a value does not fit its width. Never clamp.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
