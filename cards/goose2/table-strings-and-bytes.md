---
language: goose2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: e35229aaec013b5878b1445d450708ff95cf1378
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: 9dfeed89775786c4f27e57d0504028d15721dfdf0fbfdeedfcd5f69e87a14744
canary: sprint-cards-fd0ef18d-d0c3-4ec8-ac91-06911764c949
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e35229aaec013b5878b1445d450708ff95cf1378
PATHS: internal/codegen/goose2/slot_t04-table-strings-bytes.go, internal/codegen/goose2/runtime/slot_t04-table-strings-bytes.goose, internal/codegen/goose2/slot_t04-table-strings-bytes_test.go, compiler/carries_goose2_t04-table-strings-bytes.go
NEEDS: none
TEST: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/goose2/
DONE-WHEN: env GOOSE=$GOOSE GOOSE_STDLIB=$GOOSE_STDLIB go test -tags schema_leg_goose2 -v -count=1 -run "^TestSlot_Goose2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/goose2/
TAGS: lang=goose2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=e35229aaec013b5878b1445d450708ff95cf1378

## Native table slot

Implement the codec in `internal/codegen/goose2/runtime/slot_t04-table-strings-bytes.goose` for the pinned Goose v2026.2 compiler. The slot at BASE is a comment-only source file. The Go file `internal/codegen/goose2/slot_t04-table-strings-bytes.go` registers `registerSlot("t04-table-strings-bytes")`. Its signature only registers the slot name. The shared emitter is outside PATHS and does not call a slot emission function. Retain the registration. The compiler carry file `compiler/carries_goose2_t04-table-strings-bytes.go` governs whole-generator eligibility. This card proves the native slot directly.

The driver stages the slot under the local module filename `t04.goose` and imports it with `import .t04;`. Define the following unqualified function.

```goose
fn t04_run(tokens: u8[:][:], reply: u8[>..]&) -> bool
```

The input is a zero-based slice of borrowed ASCII byte slices. The first word is the operation. Each following word is one complete token from the contract below. The caller passes an empty growable byte array for the reply. Append exactly one printable ASCII reply using single spaces. Return `true` for both success and a protocol refusal. A `false` return signals transport failure. The driver writes the output newline. The function supplies no newline, embedded NUL or separate stdout text.

The standalone module has the standard library available. The foundation also appends this file after its core and other slot declarations in `goose2.Runtime()`, under `namespace goose2;`. Keep the module self-contained, omit a namespace declaration and prefix all slot-defined names with `t04_`. Foundation procedures such as `name_id`, `leb128_decode` and `varfile_body` in `internal/codegen/goose2/runtime.go` illustrate the public wire rules; their declarations are absent when the driver imports the standalone slot. The standard language reference is `docs/lang/goose/goose_spec.md`.

HEX uses two lowercase digits per octet, with `-` for an empty image. Integers use signed decimal with no leading zeroes or plus sign.

## Note table with bounded text and binary fields

Implement the variable (Form 1) table `t04pilot.Note` from `tables/t04pilot/Note.schema`. The fields in declaration order are title (string, at most 24 UTF-8 bytes, default empty), payload (bytes, at most 24 octets, default empty) and seq (int32, inclusive range 0 to 1000, default 7).

| Call tokens | Successful reply |
|---|---|
| `encode Note title=s:UTF8HEX payload=b:BYTEHEX seq=INT` | `ok BITS HEX` |
| `decode Note HEX` | `ok title=s:UTF8HEX payload=b:BYTEHEX seq=INT` |

The hex suffixes have even length and use lowercase. Empty fields are the literal tokens `title=s:` and `payload=b:`. Punctuation, spaces and multibyte characters in the title cross this interface as exact UTF-8 bytes. The outer transport translates payload bytes to/from padded standard base64. The native function handles the byte token. BITS on encode is eight times the byte length. Decode returns the three named fields in order.

Follow `docs/SPEC-TABLES.md` §§3–5, 16 and 22. Write form byte 01, fields in declaration order, root zero terminator, distinct 64-bit field IDs in first-use order, then their 64-bit count. Trailer words are little-endian. Each field starts with a one-based ID reference as canonical unsigned LEB128 and a kind byte. IDs are FNV-1a-64 over each field name, with multiplication modulo 2^64. Title uses kind 12 and a LEB128 byte length followed by UTF-8 (no terminator). Payload uses kind 14, a LEB128 frame length, element-kind 6, a LEB128 count and exactly that many raw bytes. Seq uses kind 4 and four little-endian bytes. Elide fields at their declared defaults and prefill them on read. Validate the frame, directory, references, terminator and trailer before committing the decoded value.

Check title length in bytes, interior zero and UTF-8 validity over its used bytes. Payload may contain any octet, including zero and invalid UTF-8 sequences. Reject oversized fields and invalid seq values without truncating. Each refusal replies by its own name. A `decode` of a damaged Form-1 frame replies `refuse wire_damaged`: malformed kind-12 text on the wire (§3), truncated payloads, noncanonical length encodings, incorrect array framing, incomplete trailers, a missing terminator, bytes between the terminator and the trailer, a reference above the ID count, a field or an ID that appears twice and an ID that is unused or out of first-use order. A `decode` of an undamaged frame whose seq is outside 0 to 1000 replies `refuse out_of_range` (§4), and one whose title or payload is longer than 24 bytes replies `refuse length_over_bound` (§4); a frame with more than one fault may reply any one of them. A structurally valid field whose ID is none of the three is skipped by its kind and length and is never refused, though damage inside it still refuses `wire_damaged` (§4). Every `encode` whose arguments fall outside the declaration replies `refuse invalid_value` (§22.2) and writes nothing: a title longer than 24 bytes, a title holding a zero byte or ill-formed UTF-8, a payload longer than 24 octets, or a seq outside 0 to 1000, including one that does not fit 32 bits. Validate writer arguments before returning bytes.

On decode, widen a stored signed 8-bit or signed 16-bit seq to the declared signed 32-bit value, then check its inclusive bounds. A structurally valid seq with an incompatible stored kind, including unsigned integers and signed 64-bit integers, replies `refuse kind_mismatch` (§4).

The empty defaults encode to `ok 80 01000000000000000000`. A public nondefault example is `encode Note title=s:6f616b20cf80 payload=b:00ff1a seq=7`, with reply `ok 344 01010c066f616b20cf80020e05060300ff1a0029601b0c6c2931dae5e9b563d0a9b8cf0200000000000000`. Exercise both directions, a 24-byte title, 24 binary octets and a nondefault seq. Derive additional expected packets from the spec or the BASE's `internal/tablewire` and `internal/tabletext` in the Go tests.

For NegativeControl use a temporary copy of a valid packet with both fields set. Change one used title byte to zero while preserving every length and the complete trailer. Require `refuse wire_damaged` on the copy and acceptance of the original, including its binary zero. Independently replace two title bytes with the overlong sequence C0 AF and verify refusal. The same bytes must round-trip unchanged when carried in payload.

## Public gate

The prewired `TestSlot_Goose2_T04TableStringsBytes` and `TestSlot_Goose2_T04TableStringsBytesNegativeControl` are in `internal/codegen/goose2/slot_t04-table-strings-bytes_test.go`. Preserve the build tag `schema_leg_goose2` and use `package goose2_test` to access the foundation's external test helpers. `goose2run(t, files, main)` writes the supplied flat filename-to-bytes map plus the complete `goose2.goose` runtime into a temporary directory, executes the indicated Goose program, and returns stdout. The Go test runs in the package directory. Read `runtime/slot_t04-table-strings-bytes.goose` there and stage its bytes as `t04.goose`.

Run a native caller that imports `.t04` and calls `t04_run` with real token slices. Run a second caller using `import goose2;` and `goose2::t04_run` so the appended slot also compiles and behaves correctly. Assert the boolean, exact reply bytes and length for a documented acceptance and refusal in both forms. Run the positive and mutation checks above against the standalone entry point. Use independent expected results, preserve `t.Parallel()` and keep fixture copies in `t.TempDir()`. A compile error, runtime failure or missing assertion is a test failure.

Run the exact DONE-WHEN command and the foundation regression suite with the same Goose toolchain environment and `go test -tags schema_leg_goose2 -skip TestSlot_ ./internal/codegen/goose2/`. Report the base failure, changed paths, final output and exit statuses. Use technical descriptions in public text.
