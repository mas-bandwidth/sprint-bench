---
language: moo2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-30cf0956-5130-45d1-94af-9ed355a33a8c
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 6f89f09c1bfacbdd0e71fcdf88a919d328b779a3
PATHS: internal/codegen/moo2/slot_t04-table-strings-bytes.go, internal/codegen/moo2/runtime/slot_t04-table-strings-bytes.moo, internal/codegen/moo2/slot_t04-table-strings-bytes_test.go, compiler/carries_moo2_t04-table-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/moo2/
DONE-WHEN: go test -tags schema_leg_moo2 -v -count=1 -run "^TestSlot_Moo2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/moo2/
TAGS: lang=moo2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=6f89f09c1bfacbdd0e71fcdf88a919d328b779a3

## Scope and native entry point

Implement the t04-table-strings-bytes codec in `internal/codegen/moo2/runtime/slot_t04-table-strings-bytes.moo`. Keep the prewired Go registration in `internal/codegen/moo2/slot_t04-table-strings-bytes.go`. The shared generator is outside PATHS. This card exercises the native slot directly. A local emission or fixture helper belongs in the slot Go file if needed. The compiler carry file in PATHS gates whole-generator support and requires no edit for this native slot.

Moo 1.3.0 executes the foundation and slot in one chunk. The runtime file already defines `Moo2.slot_t04_table_strings_bytes()`. Implement it as `function Moo2.slot_t04_table_strings_bytes(tokens)` with the scoped helper functions it needs. The driver appends its caller with the foundation's local `Moo2` in scope. Keep the chunk composable with other slots by scoping helper names and returning the result from the entry function. Read `docs/lang/moo/` for the Q48.16 number model. Use exact integer-valued limbs or decimal strings whenever intermediate values exceed that model's exact range.

The input is a one-based dense array of ASCII strings in the order shown below. The function returns one complete ASCII reply string with single spaces between tokens, without a newline, printing or raising. The caller supplies the terminating newline. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal tokens use base ten, no leading zeroes and no plus sign.

## Note table with bounded text and binary fields

Implement the variable (Form 1) table `t04pilot.Note` from `tables/t04pilot/Note.schema`. The fields in declaration order are title (string, at most 24 UTF-8 bytes, default empty), payload (bytes, at most 24 octets, default empty) and seq (int32, inclusive range 0 to 1000, default 7).

| Call tokens | Successful reply |
|---|---|
| `encode Note title=s:UTF8HEX payload=b:BYTEHEX seq=INT` | `ok BITS HEX` |
| `decode Note HEX` | `ok title=s:UTF8HEX payload=b:BYTEHEX seq=INT` |

The hex suffixes have even length and use lowercase. Empty fields are the literal tokens `title=s:` and `payload=b:`. Punctuation, spaces and multibyte characters in the title cross this interface as exact UTF-8 bytes. The outer transport translates payload bytes to/from padded standard base64. The native function handles the byte token. BITS on encode is eight times the byte length. Decode returns the three named fields in order.

Follow `docs/SPEC-TABLES.md` §§3–5, 16 and 22. Write form byte 01, fields in declaration order, root zero terminator, distinct 64-bit field IDs in first-use order, then their 64-bit count. Trailer words are little-endian. Each field starts with a one-based ID reference as canonical unsigned LEB128 and a kind byte. IDs are FNV-1a-64 over each field name, with multiplication modulo 2^64. Title uses kind 12 and a LEB128 byte length followed by UTF-8 (no terminator). Payload uses kind 14, a LEB128 frame length, element-kind 6, a LEB128 count and exactly that many raw bytes. Seq uses kind 4 and four little-endian bytes. Elide fields at their declared defaults and prefill them on read. Validate the frame, directory, references, terminator and trailer before committing the decoded value.

Check title length in bytes, interior zero and UTF-8 validity over its used bytes. Payload may contain any octet, including zero and invalid UTF-8 sequences. Reject oversized fields and invalid seq values without truncating. Return `refuse wire_damaged` for damaged Form-1 frames, including malformed kind-12 text on the wire (§3), truncated payloads, noncanonical length encodings, incorrect array framing and incomplete trailers. Validate writer arguments before returning bytes.

The empty defaults encode to `ok 80 01000000000000000000`. A public nondefault example is `encode Note title=s:6f616b20cf80 payload=b:00ff1a seq=7`, with reply `ok 344 01010c066f616b20cf80020e05060300ff1a0029601b0c6c2931dae5e9b563d0a9b8cf0200000000000000`. Exercise both directions, a 24-byte title, 24 binary octets and a nondefault seq. Derive additional expected packets from the spec or the BASE's `internal/tablewire` and `internal/tabletext` in the Go tests.

For NegativeControl use a temporary copy of a valid packet with both fields set. Change one used title byte to zero while preserving every length and the complete trailer. Require `refuse wire_damaged` on the copy and acceptance of the original, including its binary zero. Independently replace two title bytes with the overlong sequence C0 AF and verify refusal. The same bytes must round-trip unchanged when carried in payload.

## Public gate

Replace both failing stubs, `TestSlot_Moo2_T04TableStringsBytes` and `TestSlot_Moo2_T04TableStringsBytesNegativeControl`, in the test file in PATHS. Use `t.Parallel()` and stage test files in `t.TempDir()`. Use `mustPass(t, generated, driver)` with the embedded foundation and slot. The Moo driver calls `Moo2.slot_t04_table_strings_bytes` with token arrays, checks the complete reply, and prints PASS after its assertions. Exercise the same function in the driver layout of foundation source, slot source and caller in one chunk. Derive expected bytes and values independently of the candidate codec. Keep all codec decisions in the native slot. Check both directions and the exact refusal on each mutation. A matching encoder and decoder alone can agree on the same defect.

Run the exact DONE-WHEN command above and the foundation regression suite, `go test -tags schema_leg_moo2 -skip TestSlot_ ./internal/codegen/moo2/`. Report the base failure, edited paths, full final gate output and exit status. Describe only the technical change in public text.
