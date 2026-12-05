---
language: go2
feature: strings and bytes
slot: p06-strings-bytes
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: f5704567c9933954a3b935c9d3b9de06d175821db4f227f4b1037b2e85512f96
canary: sprint-cards-c210c6bf-5752-4731-94f9-8c6c940e74c1
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_p06-strings-bytes.go, internal/codegen/go2/runtime/slot_p06-strings-bytes.go.tmpl, internal/codegen/go2/slot_p06-strings-bytes_test.go, compiler/carries_go2_p06-strings-bytes.go, internal/codegen/go2/runtime/slot_p06-strings-bytes.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P06StringsBytes(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=p06-strings-bytes surface=packet wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# p06-strings-bytes

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_p06-strings-bytes.go` calls `registerSlot("p06-strings-bytes", unimplemented("p06-strings-bytes"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `go2.go` (a shared file, outside PATHS) refuses string and bytes fields (`refuseField`: only `bool`, `bits(N)` and integer kinds pass), and this card does not change that: it does not generate code from a schema, its vectors exercise the slot's runtime codec directly. Make the hook return `nil` (`registerSlot("p06-strings-bytes", func(*ir.Unit) error { return nil })`, which needs `import "github.com/mas-bandwidth/schema/v3/ir"` in that file; the stub has no imports); nothing else in this file is required.
- `internal/codegen/go2/runtime/slot_p06-strings-bytes.go.tmpl` is a runtime template holding only two comment lines and `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into each test module (replacing `{{.Package}}`), so code here is compiled with the emitted package and with the shared runtime.
- `internal/codegen/go2/slot_p06-strings-bytes_test.go` holds `TestSlot_Go2_P06StringsBytes` and `TestSlot_Go2_P06StringsBytesNegativeControl`, both `t.Parallel()` then `t.Fatalf` at base.
- `compiler/carries_go2_p06-strings-bytes.go` holds only `//go:build schema_leg_go2`, `package compiler` and a comment. Leave it empty (a comment is fine).
- `internal/codegen/go2/runtime/slot_p06-strings-bytes.go` does not exist at base. You create it (see the trial contract). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile the `runtime/` directory (no gate runs `go build ./...` or `go vet ./...`).

The shared runtime `internal/codegen/go2/runtime.go.tmpl` (outside PATHS, rendered as `runtime.go` into every `go2run` module) already provides, in the test module's package: `NewBitWriter(buf []byte) *BitWriter` (buf length a multiple of 8 bytes, large enough for the packet) with `PutBits(value uint64, n int)` (n in [1,32]; it panics outside that), `PutValue(value uint64, n int)` (n in [1,64], low 32 bits first), `Align()` (zero-pads to the next byte boundary), `BitsWritten() int64` and `Finish() []byte`; `NewBitReader(buf []byte) *BitReader` with `GetBits(n int) (uint32, bool)` (false on exhaustion, which poisons the reader), `GetValue(n int) (uint64, bool)`, `Align() bool` (false on nonzero padding or exhaustion), `BitsRead() int64` and `Finish() bool` (the read-side END); `ValidUTF8(b []byte) bool` (well-formed UTF-8, refusing overlongs, surrogates, code points above U+10FFFF, truncated sequences, bare continuations, 0xFE/0xFF) and `HasNUL(b []byte) bool`; and the error types `*Refused{Reason string}` and `*InvalidValue{Reason string}`. There is no byte-copy primitive (`PUT_BYTES`/`GET_BYTES`) in it: this slot adds one. It also declares unexported helpers (`bytesEqual`, `appendU16`, `appendU32`, `appendU64`, `u16le`, `u32le`, `u64le`, `kindWidth`, `skipField`, `idsDistinct`), so give every package-level name you add to the template the prefix `p06` to avoid a clash with it or with other slots' templates.

## THE STANDARD

Work strictly from `docs/PORT-GO2.md` and the shared standard: docs/SPEC.md §4.3, §4.7 and §5, and docs/PACKET-WIRE-ALGORITHM.md §1.3 (PUT_BYTES / GET_BYTES), §2.1 (bits_required), §2.4 (row `string(N)` / `bytes(N)`), §3.2 (GET_RANGED), §3.3 (rows `bytes(N)`, `string(N)`), §3.6 (`string(N)` content), §3 (END) and §6 (the oracle). Read expected bytes and bit counts from `testdata/` and `third_party/`. Never hardcode them in the runtime or the test.

- `string(N)` / `bytes(N)`: `PUT_RANGED(length, 0, N)` (the length in `bits_required(0, N)` = `bits.Len64(uint64(N))` bits; zero bits when N is 0), then `PUT_BYTES(payload, length)`, which aligns first (zero padding to the next byte boundary) and then copies the used bytes. Length 0 still aligns.
- Read: `length = GET_RANGED(0, N)`, refusing a length above N; then `GET_BYTES`: align (nonzero padding refuses), then refuse when fewer than `length` whole bytes remain, then copy. For `string` only, refuse an interior 0x00 anywhere in the used bytes, then refuse ill-formed UTF-8 (Unicode Table 3-7), in that order. `bytes` has neither check. Bytes past the used length are never read or rewritten.
- Write (Go refuses every write contract in every build, SPEC §5.1): refuse a length above N, and for `string` a used byte 0x00 or ill-formed UTF-8, with `*InvalidValue`. Its `Reason` carries the same token the trial contract returns for that case: `value_out_of_range` (length above N), `embedded_nul`, `invalid_utf8`.
- The logical bit count includes the length bits and the alignment padding; a packet read ends with END (a whole byte left over or a nonzero unused bit in the final byte refuses).

## THE TASK

1. In the runtime template implement the field and byte operations below over the shared bit cursor. The field is part of a stream: use the caller's current position, align before the payload even when empty, and leave the cursor immediately after the payload. The caller may read or write another field before finishing the packet. Use these package-level signatures in the rendered package:

   - `func p06Write(w *BitWriter, isString bool, max int, payload []byte) error` and `func p06Read(r *BitReader, isString bool, max int) ([]byte, error)`.
   - `func p06WriteBytes(w *BitWriter, payload []byte)` and `func p06ReadBytes(r *BitReader, n int) ([]byte, error)` copy exactly the supplied number of bytes after alignment, without a length prefix. The caller supplies sufficient output storage.
   - Return nil on success. For field validation failures on write return a non-nil `*InvalidValue`; on read return a non-nil `*Refused`. Its `Reason` field is the exact refusal token below. The template field reader leaves the whole-packet END check to its caller.
   - The standalone codec below handles one complete packet. The referee independently runs this codec and the template rendered with the foundation and all BASE slot templates.
2. Standalone runtime: create `runtime/slot_p06-strings-bytes.go` with exactly the functions in the trial contract below (it may repeat the template's logic; it cannot import it or the shared runtime, so it carries its own bit handling).
3. Test: `internal/codegen/go2/slot_p06-strings-bytes_test.go`. Use the package's `go2run(t, pkg, generated, testSrc)` from `foundation_test.go`. It writes a temporary module (`module go2test`, `go 1.26`) holding the rendered `runtime.go`, every rendered slot template, your `generated` files and `testSrc` as `oracle_test.go`, then runs `go test -count=1 ./...` with a 60-second timeout. Pass `nil` for `generated` and drive the template codec from `testSrc` (declare `package <pkg>`). Hand fixture data to the module with `fixtureBytes(t, rel)` (reads `testdata/wire/<rel>`), `fixtureText(t, rel)` (the same file, whitespace-trimmed) and `byteLiteral(b)` (a `[]byte{0x.., ...}` Go literal). `foundation_test.go` also provides `writeFile(t, path, content)` and `repoRoot(t)` (the repository root); read `third_party/` files with `os.ReadFile(filepath.Join(repoRoot(t), ...))` and parse them in the outer test (or embed their text into `testSrc`). Also exercise `runtime/slot_p06-strings-bytes.go` itself: copy it with a `package main` `_test.go` into a module in `t.TempDir()` (`go.mod`: `module trial`, `go 1.26`) and run `go test -count=1 ./...` there the same way (`exec.CommandContext` with a timeout, the inherited environment, `cmd.Dir` set). Keep `t.Parallel()` in both tests, and use no network.

Positive vectors:
- `testdata/wire/chat.bin` (13 bytes; `testdata/wire/chat.bits` holds `104`) is the `Chat` type in `examples/Wire.schema`: `text string(MaxChatLength)`, where `MaxChatLength = 256` is declared in `examples/Constants.schema`. So the length rides in 9 bits (11 in the golden), then 7 bits of zero alignment padding, then the 11 used bytes `wire parity`. Read it as one packet (field read, then END), check the text, check the bit count against `.bits`, then write the text back and compare the bytes and the bit count.
- `third_party/serialize.py/conformance/string.txt` and `third_party/serialize.py/conformance/bytes.txt`: run every record. Records are separated by blank lines; lines starting with `#` are comments. A record has `operation string|bytes`, `name <id>`, `param` lines, a `bytes` line (space-separated hex pairs, nothing after `bytes` for an empty stream), then either `expect value = <hex pairs>` (the used payload; nothing after `=` for an empty payload) with `consumed C` (bits read), or `expect refused <reason>`. These are single-field reads, not packets: do not apply END. A record with `writer canonical` must also re-encode: writing the expected value reproduces `bytes` exactly.
  - `string`: `param buffer_size = B` is classic serialize's buffer size, and the field is `string(B - 1)` (the length range is [0, B - 1]; `B = 16` is a 4-bit length, `B = 1` is `string(0)`, a zero-bit length). Refusals: `value_out_of_range` (length above N), `nonzero_padding`, `past_end`, `embedded_nul`, `invalid_utf8` must each refuse; `string-refuse-nul-before-encoding` (`02 FF 00`) shows the interior-null check runs before the UTF-8 check.
  - `bytes`: this is the bare byte primitive with no length field. `param preceding_bits = P` means P bits of some value are read first (skip nothing when P is 0), then `GET_BYTES` of `param count = C` bytes (align, then C bytes); `consumed` counts the preceding bits too. To re-encode, write the P preceding bits with the value they were read as, then `PUT_BYTES` of the payload. `nonzero_padding` and `past_end` must refuse; `bytes-refuse-padding-before-a-truncated-payload` shows the align check runs before the remaining-length check.

Refusals (each must refuse, never truncate or clamp): an interior 0x00 in the used bytes of a `string` (read and write); overlong UTF-8 `C0 AF` in a `string` (read and write); a length one above N (read: a length field above N where the field width leaves room, for example 9 in `string(8)`; write: N+1 payload bytes).

NegativeControl: copy `chat.bin` into `t.TempDir()`, replace one used payload byte (for example the space at payload index 4) with 0x00, read the copy as `string(256)`, and require an interior-null refusal. The test fails if the read accepts.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- The referee copies only `internal/codegen/go2/runtime/slot_p06-strings-bytes.go` next to its own `driver.go` (`package main`; it declares `main` and helpers whose names start with `trial`), writes `go.mod` (`module trial`, `go 1.26`), and builds with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -o driver driver.go slot_p06-strings-bytes.go`. So the file is `package main`, with no `func main`, no build constraint, standard-library imports only, and every package-level name other than the two below starting with `p06`. A missing function fails the build. It defines:
  - `func p06Decode(isString bool, max int, in []byte) (payload []byte, bits int, reason string)`
  - `func p06Encode(isString bool, max int, payload []byte) (out []byte, bits int, reason string)`
- `isString` selects `string(max)` (true) or `bytes(max)` (false); `max` is N, at least 0. Exercise capacities from 0 through 65535, including two-octet length prefixes and payloads longer than 255 bytes. For example, a 256-byte payload at capacity 300 has length bytes `00 01` when the field starts at bit zero. The payload follows those two bytes. Read both the low and high length bits before checking the bound.
- On refusal the other results are ignored.
- `reason` is `""` on success, otherwise exactly one of these tokens, which the driver prints as the refusal (any other string fails the case): `past_end` (a read past the packet end; `third_party/serialize.py/conformance/bits.txt:154`), `trailing_data` (a whole byte left after the object; `third_party/serialize.py/conformance/end.txt:39`) and `nonzero_padding` (a nonzero unused bit in the final byte, `third_party/serialize.py/conformance/end.txt:66`, or nonzero align padding, `third_party/serialize.py/conformance/align.txt:86`); `embedded_nul` (a 0x00 among the used bytes of a string; `third_party/serialize.py/conformance/string.txt:167`) and `invalid_utf8` (ill-formed UTF-8; `third_party/serialize.py/conformance/string.txt:212`); `value_out_of_range` for a value, length or step off its declared range, used in BOTH directions here (the corpus's read-side spelling, `third_party/serialize.py/conformance/string.txt:121`; this card's contract also uses it on write). These are the conformance corpus's tokens, and they are what the referee scores. docs/PACKET-WIRE-ALGORITHM.md §3 END says only `REFUSE`, and docs/SPEC.md §5.1 says only "refused" for these rows; SPEC §5.1 row 10's recommended `out_of_range` (read) and `invalid_value` (write), which it names for compressed and ranged floats, are not what the referee accepts.
- `p06Decode` reads `in` as one packet holding the one field, in stream order: the length field (too few bits is `"past_end"`; a length above `max` is `"value_out_of_range"`), the align (nonzero padding is `"nonzero_padding"`), the payload (fewer than `length` bytes left is `"past_end"`), for a string the interior-null check (`"embedded_nul"`) then the UTF-8 check (`"invalid_utf8"`), then END (a whole byte left over is `"trailing_data"`). On success it returns the used payload bytes and `bits` = the logical bit count (length bits + padding + 8 * length).
- `p06Encode` refuses `len(payload) > max` as `"value_out_of_range"`, then for a string a 0x00 byte as `"embedded_nul"`, then ill-formed UTF-8 as `"invalid_utf8"`. Otherwise it returns the packet bytes (the length LSB-first in `bits_required(0, max)` bits, zero padding to the byte boundary, the payload) and `bits` = their logical bit count, with `len(out) == (bits + 7) / 8`.

## N = 0, AND WHERE THE TEXT RULES COME FROM

- `max` may be 0. A `string(0)` or `bytes(0)` field's length takes `bits_required(0, 0) = 0` bits (PACKET-WIRE-ALGORITHM §2.1: zero bits when min == max), so nothing is written or read for the length and the only payload is the empty one; a non-empty payload is refused as an over-long length. The pinning record is `string-buffer-size-1-zero-bit-length-field` (`third_party/serialize.py/conformance/string.txt:99`; the corpus's `buffer_size = B` is `string(B - 1)`, so `buffer_size = 1` is N = 0): empty `bytes`, `expect value =` (empty), `consumed 0`. 
- The NUL and UTF-8 rules are docs/SPEC.md §4.7 ("Strings and byte blocks") and docs/PACKET-WIRE-ALGORITHM.md §3.6 (`string(N)` content: interior `0x00`, then well-formedness: overlong forms, surrogates, code points above `10FFFF`, truncated sequences, bare continuations, `0xFE`/`0xFF`). SPEC §5.1's writer table (row 8) only says such text is refused; cite §4.7 and §3.6 for the rules and the corpus for the tokens.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly those in PATHS.
