---
language: goose2
feature: packet arrays
slot: p07-packet-arrays
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: PENDING
canary: sprint-cards-97a597ca-fd00-48f9-a0c3-575b48727fc9
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p07-packet-arrays.go, internal/codegen/goose2/runtime/slot_p07-packet-arrays.goose, internal/codegen/goose2/slot_p07-packet-arrays_test.go, compiler/carries_goose2_p07-packet-arrays.go
NEEDS: none
TEST: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p07-packet-arrays.go` only calls `registerSlot("p07-packet-arrays")`. The shared emitter `goose2.go` (outside PATHS) refuses every construct this slot names, so a slot hook cannot change that and this card does not touch `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p07-packet-arrays.goose` is a comment-only stub. It is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no `import` line, no use of any other runtime declaration (`BitReader`, `get_value`, ...), and names that cannot collide with the core or with other slot files (prefix every declaration with `p07_`).
- Core runtime (goose2::), usable from tests: `bit_reader(data)`, `get_value(r, n) -> u64` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read`, `reader_end(r) -> bool` (packet end: trailing byte or nonzero padding is false), `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `w.bits_written`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p07-packet-arrays.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`), `mustContain(t, got, want)` and `emit(t, base, schemaText)` (compiles schema text and returns the emitted `.goose` files). The slot test at base is `package goose2` with the `//go:build schema_leg_goose2` tag; keep the tag and change its package clause to `goose2_test` to use them. The test runs in the package directory, so `os.ReadFile("runtime/slot_p07-packet-arrays.goose")` reads the slot file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint16` and array rows) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.1 (`bits_required`), §2.3 and §3.3 (the fixed and counted array rows of `WRITE_FIELD` and `READ_FIELD`, with §3.2 `GET_RANGED` for the count code) and §3 (`END`).

The field is an array of bare `uint16`. Two shapes:

- A fixed array `[N]uint16` has no count prefix: exactly N elements, each 16 raw bits, in order. The logical bit count is `16 * N`.
- A counted array `[Min..Max]uint16` carries the element count first: the count code `count - Min` in `bits_required(0, Max - Min)` bits (zero bits when `Min == Max`), then the elements with no intervening alignment. The logical bit count is `bits_required(0, Max - Min) + 16 * count`.

Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero. A read whose count code is above the declared span refuses before reading any element; it never clamps. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

Refusals: this card's tokens are `value_out_of_range` (a read count code beyond the declared span), `invalid_value` (a write-side count or element outside its domain), `past_end`, `nonzero_padding` and `trailing_data` (the packet-end rules of §3, in that stream order: the count check, the field read, then the end checks). The slot functions return an `i64` status; each code is exactly one token (the driver prints `refuse <token>`):

| code | token | when |
|---|---|---|
| `0` | (none) | accepted |
| `1` | `past_end` | a packet shorter than the field |
| `2` | `nonzero_padding` | a set unused bit in the final byte |
| `3` | `trailing_data` | a whole byte left after the field |
| `4` | `value_out_of_range` | a read count code beyond the declared span |
| `5` | `invalid_value` | a write-side count or element outside its domain |

## THE TASK

Tests, in `internal/codegen/goose2/slot_p07-packet-arrays_test.go`:

- `TestSlot_Goose2_P07PacketArrays`:
  - Compile the slot file alone exactly as the trial driver does: pass its text as `p07.goose` beside a `main.goose` that starts with `import .p07;` and does not import `goose2`, and run it with `goose2run`. Also run `goose check` on the slot file in an empty `t.TempDir()` with the binary `gooseBinary(t)` (in `foundation_test.go`) returns (`GOOSE`, else `goose` on PATH, else the `goose-v2026.2` SDK paths it lists) and require it to succeed.
  - Assert every element, the bit count and the bytes in both directions: fixed `encode` of `1,2,3,4` for `[4]uint16` is `ok 64 0100020003000400` and decoding that image returns the same elements; counted `encode` of `1,2` for `[2..6]uint16` is `ok 35 0800100000` (the zero count code in 3 bits, then the two elements) and decoding returns them; `encode counted 0 6 -` is `ok 3 00` while `encode counted 2 6 -` refuses. Then the refusals by status code (table above): a spare count code (`decode counted 2 6 07`, `value_out_of_range` before reading any elements), a fixed array with the wrong element count (`invalid_value`), a counted array outside its bounds (`invalid_value`), an element outside `uint16` (`invalid_value`), a packet shorter than the field (`past_end`), a whole byte longer (`trailing_data`), and nonzero terminal padding (`nonzero_padding`). Print every verdict, refusals included, and assert the markers on the Go side.
- `TestSlot_Goose2_P07PacketArraysNegativeControl`: take the valid counted packet `0800100000` in memory, set its count code to 7 (byte `07` in place of `08`'s low bits, giving packet `0f00100000`'s count field), and require the read to refuse as `value_out_of_range`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p07-packet-arrays.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p07.goose`, and builds a driver that does `import .p07;` and calls these two functions unqualified, under `goose-v2026.2`. Define exactly:
  - `fn p07_encode(counted: bool, min: u64, max: u64, values: u64[:], out: u8[>..]&) -> i64, i64`
  - `fn p07_decode(counted: bool, min: u64, max: u64, raw: u8[:], out: u64[>..]&) -> i64, i64`
- For a fixed array `counted` is false and `min == max` is its length. `p07_encode` appends the packet bytes to `out` and returns `0, bits`; it returns status `5` (`invalid_value`, appending nothing) for a wrong count or an element past `uint16`. `p07_decode` appends the elements to `out` and returns `0, bits`; on refusal it appends nothing and returns the status table's code, with the count check before the field read and the end checks after it.
- The referee's driver passes the request as a token line (tokens arrive as one line on stdin, and as program arguments after `--`): requests are five tokens, `encode|decode fixed|counted MIN MAX PAYLOAD`. For `encode`, PAYLOAD is the comma-separated decimal elements, or `-` for an empty list; for `decode`, PAYLOAD is the lowercase hex packet, or `-` for empty input. On success `encode` returns `ok BITS HEX` and `decode` returns `ok BITS VALUES` (the comma-separated unsigned decimal elements, or `-` for an empty list); a refusal returns `refuse <token>`. BITS is the logical bit position just after the last element.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
