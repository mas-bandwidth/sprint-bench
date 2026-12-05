---
language: goose2
feature: packet structs and unions
slot: p08-packet-structs-unions
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
revision: 4
cases_sha256: db835ad9fb9f435c9d4ea1a185ad0465fa713ae1ee1ff2130ce8e6c59e7af581
canary: sprint-cards-d1fabb69-0ebb-484f-a79c-b5a9885d936c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_p08-packet-structs-unions.go, internal/codegen/goose2/runtime/slot_p08-packet-structs-unions.goose, internal/codegen/goose2/slot_p08-packet-structs-unions_test.go, compiler/carries_goose2_p08-packet-structs-unions.go
NEEDS: none
TEST: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_P08PacketStructsUnions(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=p08-packet-structs-unions surface=packet wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## THE REPOSITORY

mas-bandwidth/schema at the BASE commit above, with the goose2 target foundation in place: the packet and table emitter (`internal/codegen/goose2/goose2.go`), the Goose runtime core (`internal/codegen/goose2/runtime.go`) and the slot stubs at their final paths. The Goose language reference is `docs/lang/goose/` (`goose_spec.md`, `stdlib.md`, `packages.md`, `testing.md`); read it before writing any Goose. Edit only the files in PATHS.

What is at base, and what it means for this card:

- `internal/codegen/goose2/slot_p08-packet-structs-unions.go` only calls `registerSlot("p08-packet-structs-unions")`. The shared emitter `goose2.go` (outside PATHS) refuses every construct this slot names, so a slot hook cannot change that and this card does not touch `Generate`. The Go file needs no change, unless your test wants an unexported helper there.
- `internal/codegen/goose2/runtime/slot_p08-packet-structs-unions.goose` is a comment-only stub. It is used in two ways, and must compile in both:
  1. `Runtime()` (runtime.go) returns the core runtime (`namespace goose2;`) with every `runtime/slot_*.goose` appended in file-name order. That is the `goose2.goose` that emitted code and tests `import goose2;`, so declarations here become `goose2::<name>`.
  2. The trial driver compiles the file alone (contract below), with no `goose2` runtime present.
  So the file must be self-contained: no `namespace` line, no `import` line, no use of any other runtime declaration (`BitReader`, `get_value`, ...), and names that cannot collide with the core or with other slot files (prefix every declaration with `p08_`).
- Core runtime (goose2::), usable from tests: `bit_reader(data)`, `get_value(r, n) -> u64` (n in 1..64, low 32 bits first), `r.failed`, `r.bits_read`, `reader_end(r) -> bool` (packet end: trailing byte or nonzero padding is false), `bit_writer()`, `put_value(w, value: u64, n)`, `flush(w)`, `writer_finish(w) -> u8[>..]`, `w.bits_written`, `bytes_equal(a, b)`. In Goose, `embed_file("name")` reads a file placed beside the program.
- `compiler/carries_goose2_p08-packet-structs-unions.go` stays empty: the packet surface has no compiler carry gate.
- Test helpers live in `internal/codegen/goose2/foundation_test.go`, which is `package goose2_test`: `goose2run(t, files, main)` (writes `files` plus `goose2.goose` into a temp dir and runs `goose <main>`, returning stdout; it fails the test on a compile or run error), `fixture(t, rel)` (reads `testdata/<rel>`), `mustContain(t, got, want)` and `emit(t, base, schemaText)` (compiles schema text and returns the emitted `.goose` files). The slot test at base is `package goose2` with the `//go:build schema_leg_goose2` tag; keep the tag and change its package clause to `goose2_test` to use them. The test runs in the package directory, so `os.ReadFile("runtime/slot_p08-packet-structs-unions.goose")` reads the slot file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the field table) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §1.4 (`PUT_VALUE`/`GET_VALUE`), §2.4 (`WRITE_SCALAR`), §3.3 (`READ_SCALAR`) and §3 (`END`). The two layouts are the packet types `ArmsDisagree` and `HoldsUneven` of `examples/Joins.schema`.

Bits pack LSB-first, fields in wire order, each field at its declared width with no padding:

| layout | fields in wire order |
|---|---|
| `ArmsDisagree` | LEAD (5 bits), FLAG (1 bit), then A (11 bits) when FLAG = 1 or B (3 bits) when FLAG = 0, then TAIL (7 bits). Both A and B are passed on encode; the untaken side consumes zero bits and reads back as zero. |
| `HoldsUneven` | LEAD (5 bits), TAG (2 bits), then the selected arm, then TAIL (11 bits). TAG = 0 selects None (zero payload bits, ARM = 0 on the wire surface), TAG = 1 selects a 3-bit arm, TAG = 2 selects a 37-bit arm. TAG = 3 refuses on decode. |

A whole packet ends per §3 (`END`, finished once, after the tail): a whole byte left after the packet body refuses as `trailing_data`, and that check takes precedence over a set bit in the unused portion of the final byte, which refuses as `nonzero_padding`. A field running past the end of the packet refuses as `past_end`. A bad union tag ends decoding at the tag. Never hardcode a fixture's bytes or bit counts in the runtime or the test.

Refusals: this card's tokens are `past_end` (a short field), `value_out_of_range` (a union tag of 3 on decode), `trailing_data` (a whole byte after the packet body; it takes precedence over padding), `nonzero_padding` (a set bit in the final byte's unused portion) and `invalid_value` (a write-side value outside its field's domain). The slot functions return an `i64` status; each code is exactly one token (the driver prints `refuse <token>`):

| code | token | when |
|---|---|---|
| `0` | (none) | accepted |
| `1` | `past_end` | a short field |
| `2` | `nonzero_padding` | a set bit in the final byte's unused portion |
| `3` | `trailing_data` | a whole byte after the packet body |
| `4` | `value_out_of_range` | a union tag of 3 on decode |
| `5` | `invalid_value` | a write-side value outside its field's domain |

## THE TASK

Tests, in `internal/codegen/goose2/slot_p08-packet-structs-unions_test.go`:

- `TestSlot_Goose2_P08PacketStructsUnions`:
  - Compile the slot file alone exactly as the trial driver does: pass its text as `p08.goose` beside a `main.goose` that starts with `import .p08;` and does not import `goose2`, and run it with `goose2run`. Also run `goose check` on the slot file in an empty `t.TempDir()` with the binary `goose2run` uses (`GOOSE`, else `goose` on PATH, else `$GOOSE`) and require it to succeed.
  - Assert every field value, the bit count and the bytes in both directions against the public vectors: `encode ArmsDisagree 21 0 1234 5 99` is `ok 16 55c7`; `encode ArmsDisagree 21 1 1234 5 99` is `ok 24 b534c7`; `encode HoldsUneven 21 0 0 1500` is `ok 18 15ee02`; `encode HoldsUneven 21 1 5 1500` is `ok 21 b57217`; `encode HoldsUneven 21 2 123456789012 1500` is `ok 55 550a8d4c5fce5d`; each decode returns the same fields with the untaken `ArmsDisagree` side read back as zero. Then the refusals by status code (table above): a bad union tag (`value_out_of_range`, decoding stops at the tag), a short field (`past_end`), a trailing whole byte (`trailing_data`, taking precedence over nonzero final-byte padding), nonzero terminal padding (`nonzero_padding`), and out-of-domain writer arguments (`invalid_value`: a LEAD of 32, an A of 2048 on the taken side, a TAG of 3 on encode, an arm past its width, a TAIL past its width). Print every verdict, refusals included, and assert the markers on the Go side.
- `TestSlot_Goose2_P08PacketStructsUnionsNegativeControl`: take the valid wide packet `550a8d4c5fce5d` in memory, drop its last byte, and require the read to refuse as `past_end`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

Both tests fail at base and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## TRIAL DRIVER CONTRACT (PUBLIC GOOSE CALL SURFACE).
- The referee copies `internal/codegen/goose2/runtime/slot_p08-packet-structs-unions.goose` alone into an empty directory. It runs `goose check` on the file, copies it to `p08.goose`, and builds a driver that does `import .p08;` and calls these functions unqualified, under `goose-v2026.2`. Define exactly:
  - `fn p08_encode_arms(lead: u64, flag: u64, a: u64, b: u64, tail: u64, out: u8[>..]&) -> i64, i64`
  - `fn p08_decode_arms(raw: u8[:], out: u64[>..]&) -> i64, i64`
  - `fn p08_encode_holds(lead: u64, tag: u64, arm: u64, tail: u64, out: u8[>..]&) -> i64, i64`
  - `fn p08_decode_holds(raw: u8[:], out: u64[>..]&) -> i64, i64`
- Each encode appends the packet bytes to `out` and returns `0, bits`; on refusal it appends nothing and returns the status table's code. Each decode appends the fields in wire order to `out` (`[lead, flag, a, b, tail]` for ArmsDisagree, `[lead, tag, arm, tail]` for HoldsUneven) and returns `0, bits`, with `bits` the logical packet bits before final-byte padding; on refusal it appends nothing.
- The caller may supply a nonempty output array. Preserve every existing element in its original position. On success, append exactly the packet bytes or field values; on refusal, preserve the full array and its length. The second return value is unspecified on refusal.
- FLAG must be 0 or 1. Check the width only of the selected A or B; the unselected argument may be any u64. TAG must be 0, 1, or 2 on encode. For None, the caller supplies ARM = 0. LEAD, the selected payload, and TAIL must fit their declared widths.
- The referee's driver passes the request as a token line (tokens arrive as one line on stdin, and as program arguments after `--`): `encode ArmsDisagree LEAD FLAG A B TAIL` returns `ok BITS HEX`; `decode ArmsDisagree HEX` returns `ok BITS LEAD FLAG A B TAIL`; `encode HoldsUneven LEAD TAG ARM TAIL` returns `ok BITS HEX`; `decode HoldsUneven HEX` returns `ok BITS LEAD TAG ARM TAIL`. Numbers are unsigned decimal with no leading zeros; HEX is lowercase with two digits per byte, and an empty packet is `-`.

## PUBLIC TEXT

Technical description only: the wire contract this slot implements, the Goose surface it emits, and the oracle it proves against. Publish no change request; never rewrite history already shared.

## REPORT

Report the DONE-WHEN run (green, including the NegativeControl), confirm the foundation suite (`go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`) is still green, list the files changed in PATHS, and name the corpus oracles the test proved against.
