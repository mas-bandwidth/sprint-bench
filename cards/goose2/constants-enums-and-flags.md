---
language: goose2
feature: constants enums and flags
slot: p01-const-enum-flags
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: ecc8f9f9d9dd5d203fdd788f5e6f2abcb2c6ef450857ecc7d6843f13d4af3bac
canary: sprint-cards-f57cf103-d35d-46d3-8004-4cbce5178fce
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p01-const-enum-flags.go, internal/codegen/goose2/runtime/slot_p01-const-enum-flags.goose, internal/codegen/goose2/slot_p01-const-enum-flags_test.go, compiler/carries_goose2_p01-const-enum-flags.go
NEEDS: none
TEST: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p01-const-enum-flags surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p01-const-enum-flags.go` only calls `registerSlot("p01-const-enum-flags")`. The shared emitter `goose2.go` (outside PATHS) already emits packet `bool`, bare `uint8..uint64` and `bits(N)` fields over the core reader and writer, and refuses every construct this slot names, so a slot hook cannot change that and this card does not touch `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p01-const-enum-flags.goose` is a comment-only stub. It is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no `import` line, no use of any other runtime declaration (`BitReader`, `get_value`, ...), and names that cannot collide with the core or with other slot files (prefix every declaration with `p01_`).
- Core runtime (goose2::), usable from tests: `bit_reader(data)`, `get_value(r, n) -> u64` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read`, `reader_end(r) -> bool` (packet end: trailing byte or nonzero padding is false), `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `w.bits_written`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p01-const-enum-flags.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`), `mustContain(t, got, want)` and `emit(t, base, schemaText)` (compiles schema text and returns the emitted `.goose` files). The slot test at base is `package goose2` with the `//go:build schema_leg_goose2` tag; keep the tag and change its package clause to `goose2_test` to use them. The test runs in the package directory, so `os.ReadFile("runtime/slot_p01-const-enum-flags.goose")` reads the slot file.

## THE STANDARD

The wire for this slot is `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.2 and §3.1 (`WRITE_ITEM`/`READ_ITEM`: the constant and reserved rows), §2.4 and §3.3 (`WRITE_SCALAR`/`READ_SCALAR`: the enum and flags rows) and §3 (`END`); packet-end rules are `docs/SPEC-CONFORMANCE.md` under "Packet end and the logical bit count".

The declaration is a single 13-bit packet, fields in declaration order, LSB-first with no padding between fields:

| field | width | wire rule |
|---|---|---|
| constant | 3 bits | always the value 5 |
| reserved | 2 bits | always zero; a reader refuses a set bit |
| `state` enum | 3 bits | the ordinal: 0 is None, then the four named variants at 1..4; an ordinal past 4 is spare and refuses |
| `mask` flags | 5 bits | every pattern 0..31 is legal |

A whole packet ends per §3 (`END`): its length is exactly `ceil(13 / 8)` = 2 bytes, and the final byte's unused high bits (bits 13..15) must be zero. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

Refusals: this card's tokens are `wire` for a malformed packet and `invalid_value` for an out-of-domain writer argument. Each read-side fault has its own name at BASE; this surface reports every one of them as the one token `wire`:

| read-side fault | example | name at BASE | token |
|---|---|---|---|
| a whole byte after the packet, even a zero byte | `050000` | `trailing_data` (`third_party/serialize.py/conformance/end.txt:11`; record at line 94) | `wire` |
| a set bit among bits 13..15 | `0520` | `nonzero_padding` (`third_party/serialize.py/conformance/end.txt:13`; record at line 66) | `wire` |
| fewer than 2 bytes | `05`, `-` | `past_end` (`third_party/serialize.py/conformance/bits.txt:154`; `docs/PACKET-WIRE-ALGORITHM.md:80`) | `wire` |
| a wrong constant | `0400` | `REFUSE` (`docs/PACKET-WIRE-ALGORITHM.md:398`; the corpus at BASE has no const record) | `wire` |
| a set reserved bit | `0d00` | `REFUSE` (`docs/PACKET-WIRE-ALGORITHM.md:399`; no corpus record) | `wire` |
| an enum ordinal past 4 | `a500` | `value_out_of_range` for a ranged value past its span (`third_party/serialize.py/conformance/int.txt:89`; `docs/PACKET-WIRE-ALGORITHM.md:421` and `:450`) | `wire` |

The write-side token `invalid_value` is `docs/SPEC.md:2645` (§5.1 row 10, the recommended write-side name); an enum ordinal and a flags bit off the declaration are §5.1 rows 5 and 9 (`docs/SPEC.md:2640` and `:2644`). The slot functions return an `i64` status; each code is exactly one token (the driver prints `refuse <token>`):

| code | token | when |
|---|---|---|
| `0` | (none) | accepted |
| `1` | `wire` | a malformed packet, as above |
| `2` | `invalid_value` | a state past 4 or a mask past 31 on encode |

## THE TASK

Tests, in `internal/codegen/goose2/slot_p01-const-enum-flags_test.go`:

- `TestSlot_Goose2_P01ConstEnumFlags`:
  - Compile the slot file alone exactly as the trial driver does: pass its text as `p01.goose` beside a `main.goose` that starts with `import .p01;` and does not import `goose2`, and run it with `goose2run`. Also run `goose check` on the slot file in an empty `t.TempDir()` with the binary `goose2run` uses (`GOOSE`, else `goose` on PATH, else `$GOOSE`) and require it to succeed.
  - Assert every field value, the bit count and the bytes in both directions: encode of state 0, mask 0 is the packet `0500` (13 bits); decode of `0500` gives state 0, mask 0; the largest packet is state 4, mask 31 (`851f`). Then the refusals by status code (table above): a wrong constant (`0400`), a set reserved bit (`0d00`), a spare enum ordinal (`a500`, state 5), a wrong packet length (`05`, or `050000`), nonzero terminal padding (`0520`), and an out-of-domain writer argument (state 5, mask 32). Print every verdict, refusals included, and assert the markers on the Go side.
- `TestSlot_Goose2_P01ConstEnumFlagsNegativeControl`: take the valid packet `0500` in memory, set one reserved bit (giving `0d00`), and require the read to refuse, while the unmodified packet read the same way succeeds. Removing the reserved-bit check must turn this test red.

Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p01-const-enum-flags.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p01.goose`, and builds a driver that does `import .p01;` and calls these two functions unqualified, under `goose-v2026.2`. Define exactly:
  - `fn p01_encode(state: u64, mask: u64, out: u8[>..]&) -> i64, i64`
  - `fn p01_decode(raw: u8[:], out: u64[>..]&) -> i64, i64`
- `p01_encode` appends the two packet bytes to `out` and returns `0, 13`; it returns status `2` (`invalid_value`, appending nothing) when the state or mask is out of domain. `p01_decode` appends `[state, mask]` to `out` and returns `0, 13`; it returns status `1` (`wire`, appending nothing) for every malformed packet above.
- The referee's driver passes the request as a token line (tokens arrive as one line on stdin, and as program arguments after `--`): `encode Sample STATE MASK` returns `ok 13 HEX`, `decode Sample HEX` returns `ok 13 STATE MASK`, a malformed packet returns `refuse wire` and an out-of-domain writer argument returns `refuse invalid_value`. HEX is lowercase hexadecimal, a hyphen for zero bytes.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
