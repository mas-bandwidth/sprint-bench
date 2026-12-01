---
language: cpp2
feature: table strings and bytes
slot: t04-table-strings-bytes
base: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-cabbc5cd-6f20-4050-a8ec-7b0602b0881a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 5baf8fcae1c28b7c8f68ef4ba5a4588145741f69
PATHS: internal/codegen/cpp2/slot_t04-table-strings-bytes.go, internal/codegen/cpp2/runtime/slot_t04-table-strings-bytes.hpp, internal/codegen/cpp2/slot_t04-table-strings-bytes_test.go, compiler/carries_cpp2_t04-table-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/cpp2/
DONE-WHEN: go test -tags schema_leg_cpp2 -v -count=1 -run "^TestSlot_Cpp2_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/cpp2/
TAGS: lang=cpp2 slot=t04-table-strings-bytes surface=table wave=secondary base_sha=5baf8fcae1c28b7c8f68ef4ba5a4588145741f69

## Scope and native entry point

Implement the codec in `internal/codegen/cpp2/runtime/slot_t04-table-strings-bytes.hpp`. At BASE, `internal/codegen/cpp2/slot_t04-table-strings-bytes.go` registers a `func() error` slot hook that returns the named unimplemented error. Keep the single registration and make the hook report success for the implemented slot. The shared generator has no invocation of that hook. This task exercises the native header and its registered slot. The existing compiler carry stub `compiler/carries_cpp2_t04-table-strings-bytes.go` concerns whole-generator eligibility. The native-only implementation adds no compiler carry claim.

The native driver includes `slot_t04-table-strings-bytes.hpp` in a C++20 translation unit. Preserve `#pragma once`. Define this inline function in namespace `cpp2rt` in the header. Include `<cstddef>` for `std::size_t`.

```cpp
namespace cpp2rt {
inline const char *t04_run(int argc, const char *const argv[], std::size_t *reply_len);
}
```

Scope auxiliary functions to this slot, for example `cpp2rt::t04_detail`. The foundation includes the header at global scope after closing its own `cpp2rt` namespace. The trial makes the pinned `cpp2_runtime.hpp` available. You may use its public APIs and the C++ standard library.

The caller passes one complete request as `argc` borrowed, NUL-terminated ASCII strings. `argv[0]` is the operation. The program name is excluded. On success or a protocol refusal, return a borrowed pointer to one nonempty printable ASCII reply and set `*reply_len` to its exact byte length, excluding any terminator. Keep the reply storage valid through the caller's immediate write. The caller adds the newline and does not free the buffer. A null pointer or zero length is a transport failure. The function returns the complete reply without printing, CR, LF or an embedded NUL. Token boundaries, field order, letter case and single spaces in the replies below are significant. HEX uses two lowercase digits per octet, with `-` for an empty image. Decimal integers use base ten, without leading zeroes or a plus sign.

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

Implement `TestSlot_Cpp2_T04TableStringsBytes` and `TestSlot_Cpp2_T04TableStringsBytesNegativeControl` in `internal/codegen/cpp2/slot_t04-table-strings-bytes_test.go`. Preserve `t.Parallel()` and keep fixture mutations in a temporary directory. Use the package's `cpp2run(t, dir, binArgs...)`, which compiles `main.cpp` under `c++ -std=c++20 -O1 -Wall -Werror` and requires that the binary exits successfully. In `t.TempDir()`, write `[]byte(runtimeHeader)` as `cpp2_runtime.hpp`, call `stageRuntimeSlots(t, dir)` to copy the slot headers, and write a `main.cpp` that includes the slot header. For each request the caller must check the returned pointer, exact length and bytes, and exit nonzero on a mismatch. The positive test checks both directions against the independent bytes and fields described above. The negative control makes one deliberate mutation at a time and checks the named refusal. Exercise at least one accepted response and one refusal through the native return pointer and byte-count contract.

Run DONE-WHEN as written and the foundation regression suite, `go test -tags schema_leg_cpp2 -skip TestSlot_ ./internal/codegen/cpp2/`. Report the original failing test names, edited paths, complete final gate output and exit status. Use a technical description for public text.
