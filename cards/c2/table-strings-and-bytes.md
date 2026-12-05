---
language: c2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: c8552ba62114ae951e3d9f789f5c688995c6f3bc
schema: https://github.com/mas-bandwidth/schema
revision: 4
cases_sha256: 6a75ed790de6d079d47cd47e6f034f0db9c3e7444ce73c1072684cc6aa56b61c
canary: sprint-cards-caebc9dd-87a2-4909-b814-aa6d13d8e285
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: c8552ba62114ae951e3d9f789f5c688995c6f3bc
PATHS: internal/codegen/c2/slot_t04-table-strings-bytes.go, internal/codegen/c2/runtime/slot_t04-table-strings-bytes.h, internal/codegen/c2/slot_t04-table-strings-bytes_test.go, compiler/carries_c2_t04-table-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/c2/
DONE-WHEN: go test -tags schema_leg_c2 -v -count=1 -run "^TestSlot_C2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/c2/
TAGS: lang=c2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=c8552ba62114ae951e3d9f789f5c688995c6f3bc

## Scope and native entry point

Implement the codec in `internal/codegen/c2/runtime/slot_t04-table-strings-bytes.h`. At BASE, `internal/codegen/c2/slot_t04-table-strings-bytes.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_c2_t04-table-strings-bytes.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_t04-table-strings-bytes.h` in a C11 translation unit. Preserve its `C2_SLOT_T04_TABLE_STRINGS_BYTES_H` include guard. Put the definition in this header with internal linkage. Include `<stddef.h>` for `size_t`.

```c
static inline const char *c2_t04_run(int argc, const char *const argv[], size_t *reply_len);
```

Give other header-local functions a `c2_t04_` prefix. Every generated unit header includes all slot headers after `c2_runtime.h`. The trial makes the pinned foundation `c2_runtime.h` available and links `c2_runtime.c`. You may use their public APIs and the C standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

## Note table with bounded text and binary fields

Implement the variable (Form 1) table `t04pilot.Note` from `tables/t04pilot/Note.schema`. The fields in declaration order are title (string, at most 24 UTF-8 bytes, default empty), payload (bytes, at most 24 octets, default empty) and seq (int32, inclusive range 0 to 1000, default 7).

| Call tokens | Successful reply |
|---|---|
| `encode Note title=s:UTF8HEX payload=b:BYTEHEX seq=INT` | `ok BITS HEX` |
| `decode Note HEX` | `ok title=s:UTF8HEX payload=b:BYTEHEX seq=INT` |

The hex suffixes have even length and use lowercase. Empty fields are the literal tokens `title=s:` and `payload=b:`. Punctuation, spaces and multibyte characters in the title cross this interface as exact UTF-8 bytes. The outer transport translates payload bytes to/from padded standard base64. The native function handles the byte token. BITS on encode is eight times the byte length. Decode returns the three named fields in order.

Follow `docs/SPEC-TABLES.md` §§3–5, 16 and 22. Write form byte 01, fields in declaration order, root zero terminator, distinct 64-bit field IDs in first-use order, then their 64-bit count. Trailer words are little-endian. Each field starts with a one-based ID reference as canonical unsigned LEB128 and a kind byte. IDs are FNV-1a-64 over each field name, with multiplication modulo 2^64. Title uses kind 12 and a LEB128 byte length followed by UTF-8 (no terminator). Payload uses kind 14, a LEB128 frame length, element-kind 6, a LEB128 count and exactly that many raw bytes. Write seq as kind 4 and four little-endian bytes. On read, §4 admits a stored signed int8 (kind 2), int16 (kind 3), or int32 (kind 4): read the signed little-endian value at its stored width, widen it to int32, then check the inclusive bounds. A negative value or a value above 1000 refuses out_of_range. In a well-formed frame a known field with an incompatible stored kind refuses kind_mismatch, even if the numeric value fits. For seq this includes int64 (narrowing) and every unsigned integer kind (different signedness). A title requires the string kind; a payload requires the byte-array representation. A well-formed array with a legal element kind other than uint8 likewise refuses kind_mismatch. An impossible element kind or malformed framing refuses wire_damaged. Elide fields at their declared defaults and prefill them on read. Validate the frame, directory, references, terminator and trailer before committing the decoded value.

Check title length in bytes, interior zero and UTF-8 validity over its used bytes. Payload may contain any octet, including zero and invalid UTF-8 sequences. Reject oversized fields and invalid seq values without truncating. Every refusal is the reply `refuse NAME`. Decode returns `refuse wire_damaged` for damaged Form-1 frames, including malformed kind-12 text on the wire (§3), truncated payloads, noncanonical length encodings, incorrect array framing and incomplete trailers. On an undamaged frame, decode returns `refuse out_of_range` for a seq outside 0 to 1000 and `refuse length_over_bound` for a title or payload longer than 24 bytes (§4). A field whose ID is none of the three is skipped by its kind and length and is never refused, though damage inside it still refuses (§4). Validate writer arguments before returning bytes: encode returns `refuse invalid_value` (§22.2) for any argument outside the declaration, namely a title over 24 bytes, a title holding a zero byte or ill-formed UTF-8, a payload over 24 octets, or a seq outside 0 to 1000.

The empty defaults encode to `ok 80 01000000000000000000`. A public nondefault example is `encode Note title=s:6f616b20cf80 payload=b:00ff1a seq=7`, with reply `ok 344 01010c066f616b20cf80020e05060300ff1a0029601b0c6c2931dae5e9b563d0a9b8cf0200000000000000`. Exercise both directions, a 24-byte title, 24 binary octets and a nondefault seq.

Wire validation also applies to fields the Note reader skips. In an evolution packet for this exercise the writer may use signed and unsigned integer kinds 2–9, string kind 12, or kind 14 containing those integer or string elements. All wire images in this exercise fit in 4096 bytes and array counts fit a signed 32-bit integer. Other schema families (nested tables, graphs, unions and keyed collections) are separate slots. An impossible kind tag is damage. Check canonical lengths, complete UTF-8 without an interior zero, and the exact extent of every array. Its count must account for every element, including the length and used bytes of each string. Apply these structural rules even when the field ID is unknown or the stored type disagrees with the reader's known field. The reader's 24-byte limits apply only to title and payload at their declared types. A complete structurally valid unknown field is skipped. Structural damage anywhere in a packet takes precedence over a declaration-dependent kind, range or length refusal. Add public tests comparing a valid unknown field with one malformed field and a well-formed incompatible array with a malformed array. Derive additional expected packets from the spec or the BASE's `internal/tablewire` and `internal/tabletext` in the Go tests.

For NegativeControl use a temporary copy of a valid packet with both fields set. Change one used title byte to zero while preserving every length and the complete trailer. Require `refuse wire_damaged` on the copy and acceptance of the original, including its binary zero. Independently replace two title bytes with the overlong sequence C0 AF and verify refusal. The same bytes must round-trip unchanged when carried in payload.

## Public gate

Implement `TestSlot_C2_T04TableStringsBytes` and `TestSlot_C2_T04TableStringsBytesNegativeControl` in `internal/codegen/c2/slot_t04-table-strings-bytes_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `c2run(t, files, main)`, which creates a temporary directory, writes the flat file map and `main.c`, compiles under `cc -std=c11 -O1 -Wall -Werror` and returns stdout and an error. Supply `"slot_t04-table-strings-bytes.h": runtimeStub("t04-table-strings-bytes")`, `"c2_runtime.h": []byte(runtimeHeader)` and `"c2_runtime.c": []byte(runtimeSource)` in the map and include the slot header in the caller. Check compilation, process status, and the exact bytes of each reply. For roots with golden files, `readFixture(t, name)` reads relative to `testdata/wire`, while `repoRoot(t)` locates the module root. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_c2 -skip TestSlot_ ./internal/codegen/c2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
