---
language: go2
feature: integer bits
slot: p02-int-bits
base: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
revision: 4
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-24ea4b40-2b5a-4de7-8b83-b425884b255b
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 5bf7d54159a9c8d48cd37dd7a2d8cfccb9a0ae3f667190d8036d68b0762bb0a5
---
tier: pro
BASE: 62c698bc9e6abc31ea0cc1cc9caa978d88577beb
PATHS: internal/codegen/go2/slot_p02-int-bits.go, internal/codegen/go2/runtime/slot_p02-int-bits.go.tmpl, internal/codegen/go2/slot_p02-int-bits_test.go, compiler/carries_go2_p02-int-bits.go, internal/codegen/go2/runtime/slot_p02-int-bits.go
NEEDS: none
TEST: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P02IntBits(|NegativeControl)$" ./internal/codegen/go2/
DONE-WHEN: go test -tags schema_leg_go2 -v -count=1 -run "^TestSlot_Go2_P02IntBits(|NegativeControl)$" ./internal/codegen/go2/
TAGS: lang=go2 slot=p02-int-bits surface=packet wave=secondary base_sha=62c698bc9e6abc31ea0cc1cc9caa978d88577beb

# p02-int-bits

## THE REPOSITORY

`mas-bandwidth/schema` at exact commit 62c698bc9e6abc31ea0cc1cc9caa978d88577beb. The `go2` target is declared in `compiler/target_go2.go` behind `//go:build schema_leg_go2`, and its emitter lives in package `internal/codegen/go2`. This slot is one of the 36 pre-wired slots in `docs/PORT-GO2.md` "THE SLOTS". What each file in PATHS is at this base:

- `internal/codegen/go2/slot_p02-int-bits.go` calls `registerSlot("p02-int-bits", unimplemented("p02-int-bits"))`. A `slotHook` is a `func(*ir.Unit) error`, and nothing in `Generate` consults the registry, so the hook cannot emit code. `Generate` in `go2.go` (a shared file, outside PATHS) already emits `bool`, `bits(N)` and bare `uintN`/`intN` packet fields, and this card does not change that. Make the hook return `nil` (`registerSlot("p02-int-bits", func(*ir.Unit) error { return nil })`, which needs `import "github.com/mas-bandwidth/schema/v3/ir"` in that file; the stub has no imports); nothing else in this file is required.
- `internal/codegen/go2/runtime/slot_p02-int-bits.go.tmpl` is a runtime template holding only two comment lines and `package {{.Package}}`. `go2run` renders every `runtime/*.go.tmpl` into each test module (replacing `{{.Package}}`), so code here is compiled with the emitted package and with the shared runtime.
- `internal/codegen/go2/slot_p02-int-bits_test.go` holds `TestSlot_Go2_P02IntBits` and `TestSlot_Go2_P02IntBitsNegativeControl`, both `t.Parallel()` then `t.Fatalf` at base.
- `compiler/carries_go2_p02-int-bits.go` holds only `//go:build schema_leg_go2`, `package compiler` and a comment. Raw bits are not a compiler carry construct, so leave it empty (a comment is fine).
- `internal/codegen/go2/runtime/slot_p02-int-bits.go` does not exist at base. You create it (see the trial contract). It is `package main`, so nothing in the repository imports it, and `go test ./internal/codegen/go2/` does not compile the `runtime/` directory (no gate runs `go build ./...` or `go vet ./...`).

The shared runtime `internal/codegen/go2/runtime.go.tmpl` (outside PATHS, rendered as `runtime.go` into every `go2run` module) already provides, in the test module's package: `NewBitWriter(buf []byte) *BitWriter` (buf length a multiple of 8 bytes, large enough for the packet) with `PutBits(value uint64, n int)` (n in [1,32]; it panics outside that), `PutValue(value uint64, n int)` (n in [1,64], low 32 bits first; it masks, it does not check that the value fits), `Align()`, `BitsWritten() int64` and `Finish() []byte`; `NewBitReader(buf []byte) *BitReader` with `GetBits(n int) (uint32, bool)` (n in [1,32]; it panics outside that; false on exhaustion, which poisons the reader), `GetValue(n int) (uint64, bool)` (n in [1,64]), `Align() bool`, `BitsRead() int64` and `Finish() bool` (the read-side END: false for a whole byte left over or nonzero unused bits in the final byte; it does not count those bits); and the error types `*Refused{Reason string}` and `*InvalidValue{Reason string}`. It also declares unexported helpers (`bytesEqual`, `appendU16`, `appendU32`, `appendU64`, `u16le`, `u32le`, `u64le`, `kindWidth`, `skipField`, `idsDistinct`), so give every package-level name you add to the template the prefix `p02` to avoid a clash with it or with other slots' templates.

## THE STANDARD

Work strictly from `docs/PORT-GO2.md` and the shared standard: docs/SPEC.md §4.3 and §4.6, and docs/PACKET-WIRE-ALGORITHM.md §1.1 (PUT_BITS / GET_BITS), §1.4 (groups wider than 32, PUT_VALUE / GET_VALUE), §2.4 (WRITE_SCALAR rows `bool`, `bits(N)`, bare `intN`/`uintN`), §3 (END) and §6 (the oracle). Read expected bytes and bit counts from `testdata/` and `third_party/`. Never hardcode them in the runtime or the test.

- `bits(N)`: `PUT_VALUE(value, N)`, N in [1,64]; wider than 32 splits low 32 bits first.
- Bare `intN`/`uintN`: exactly N raw bits. Check a signed input against the N-bit signed range before writing. Write its low N two’s-complement bits. The generator converts through the same-width unsigned type (for example `uint64(uint8(v))` for an 8-bit field). Passing `uint64(v)` after the range check produces the same wire bits with the shared writer, which masks each chunk. On read, interpret those N bits as signed.
- `bool`: one bit, 0 or 1.
- Each primitive read checks that its chunk fits before advancing. The shared reader splits a field wider than 32 bits into a low 32-bit chunk and the remaining high bits. If only the low chunk fits, the field read fails after consuming that chunk and the reader refuses subsequent reads. A failed packet decode returns its refusal reason; its partial cursor position is unspecified. A packet read ends with END: a whole byte left over or a nonzero unused bit in the final byte refuses.
- A write of a value that does not fit its declared width is refused (Go refuses every write contract in every build, SPEC §5.1), never masked.

## THE TASK

1. Runtime template: in `runtime/slot_p02-int-bits.go.tmpl`, add `bits(N)`, bare signed/unsigned integer and `bool` helpers over the shared `*BitWriter`/`*BitReader` (names prefixed `p02`, standard library only). Writes check the width is in [1,64] and the value fits (return `*InvalidValue`, never panic); reads check the width and return `*Refused` on exhaustion. A test module streams several fields through one writer or reader with them. Take bare signed values as `int64` (and unsigned as `uint64`) with the width as a parameter, so a value outside the N-bit range (for example 128 for `int8`) can reach the check and be refused.
2. Standalone runtime: create `runtime/slot_p02-int-bits.go` with exactly the functions in the trial contract below (it may repeat the template's logic; it cannot import it or the shared runtime, so it carries its own bit cursor).
3. Test: `internal/codegen/go2/slot_p02-int-bits_test.go`. Use the package's `go2run(t, pkg, generated, testSrc)` from `foundation_test.go`. It writes a temporary module (`module go2test`, `go 1.26`) holding the rendered `runtime.go`, every rendered slot template, your `generated` files and `testSrc` as `oracle_test.go`, then runs `go test -count=1 ./...` with a 60-second timeout. Pass `nil` for `generated` and drive the template helpers from `testSrc` (declare `package <pkg>`). Hand fixture data to the module with `fixtureBytes(t, rel)` (reads `testdata/wire/<rel>`), `fixtureText(t, rel)` (the same file, whitespace-trimmed) and `byteLiteral(b)` (a `[]byte{0x.., ...}` Go literal). `foundation_test.go` also provides `writeFile(t, path, content)` and `repoRoot(t)` (the repository root); read `third_party/` files with `os.ReadFile(filepath.Join(repoRoot(t), ...))` and parse them in the outer test (or embed their text into `testSrc`). Also exercise `runtime/slot_p02-int-bits.go` itself: copy it with a `package main` `_test.go` into a module in `t.TempDir()` (`go.mod`: `module trial`, `go 1.26`) and run `go test -count=1 ./...` there the same way (`exec.CommandContext` with a timeout, the inherited environment, `cmd.Dir` set). Keep `t.Parallel()` in both tests, and use no network.

Positive vectors (decode field by field, check every value, check the bit count against the `.bits` file, pass END, then re-encode the values and compare the bytes):
- `testdata/wire/probebits.bin` (26 bytes; `testdata/wire/probebits.bits` holds `202`) is the `ProbeBits` type in `examples/Wire.schema`: `small bits(9)`, `boundary bits(33)`, `wide bits(64)`, `sensor uint32 | min = 0, max = 4294967295` and `nonce uint64 | min = 0, max = 18446744073709551615` (ranged over their whole storage width, so on the wire exactly the bare 32 and 64 raw bits). The golden decodes to small=511, boundary=0x1ffffffff, wide=0xfedcba9876543210, sensor=0xffffffff, nonce=0xffffffffffffffff.
- `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order. It decodes to exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values must reproduce the 20 bytes.
- `third_party/serialize.py/conformance/bits.txt` and `third_party/serialize.py/conformance/bool.txt`: run every record. Records are separated by blank lines; lines starting with `#` are comments. Each record has `operation bits` or `operation bool`, `name <id>`, for `bits` a `param bits = N`, a `bytes` line (space-separated hex pairs, nothing after `bytes` for an empty stream), then either `expect value = V` (decimal for `bits`, `true`/`false` for `bool`) with `consumed C` (bits read), or `expect refused past_end`. These are single-field reads, not packets: do not apply END (a record such as `bits-1-reader-ignores-trailing-bits` leaves set bits after the field). A record that also carries `writer canonical` must re-encode: writing V in N bits (or the bool) and flushing reproduces the `bytes` exactly.
- Bare signed integers: `int8` -1, `int16` -2, `int32` -2147483648 and `int64` -1 each write N raw bits equal to their same-width unsigned pattern (0xff, 0xfffe, 0x80000000, 0xffffffffffffffff, low byte first) and read back to the same signed value.

Refusals (each must refuse, never mask or clamp):
- Truncated final byte: `probebits.bin` minus its last byte refuses (the `nonce` read runs past the end).
- A write value not fitting its declared width: 512 in `bits(9)`, 2^33 in `bits(33)`, a bare `int8` value 128 or -129.
- A width outside [1,64] (0 or 65) refuses on read and on write, without panicking.
- Through `p02Decode`: nonzero unused bits in the final byte, a slice one byte short and a slice one byte long.

NegativeControl: copy `probebits.bin` into `t.TempDir()`, drop its last byte, read the copy through the `ProbeBits` field sequence, and require a refusal (the test fails if every read accepts). Do it inside a `go2run` module or through the standalone file; either way the refusal must come from the slot's runtime code.

## TRIAL DRIVER CONTRACT (PUBLIC NATIVE CALL SURFACE).
- For standalone calls the referee copies `internal/codegen/go2/runtime/slot_p02-int-bits.go` next to its own `driver.go` (`package main`; it declares `main` and helpers whose names start with `trial`), writes `go.mod` (`module trial`, `go 1.26`), and compiles it with the driver and the rendered template surface below, with CGO disabled and module downloads off. So the file is `package main`, with no `func main`, no build constraint, standard-library imports only, and every package-level name other than the two below starting with `p02`. A missing function fails the build. It defines:
  - `func p02Decode(widths []int, in []byte) (values []uint64, bits int, reason string)`
  - `func p02Encode(widths []int, values []uint64) (out []byte, bits int, reason string)`
- `widths` is one packet's fields in declaration order, each the field's wire width in bits (a `bits(N)` field is N, a bare `uint32` is 32). The values are the raw unsigned field values.
- `reason` is `""` on success, otherwise exactly one of these tokens, which the driver prints as the refusal (any other string fails the case): `past_end` (a read past the packet end; `third_party/serialize.py/conformance/bits.txt:154`), `trailing_data` (a whole byte left after the object; `third_party/serialize.py/conformance/end.txt:39`) and `nonzero_padding` (a nonzero unused bit in the final byte, `third_party/serialize.py/conformance/end.txt:66`, or nonzero align padding, `third_party/serialize.py/conformance/align.txt:86`); `value_out_of_range` for a value, length or step off its declared range, used in BOTH directions here (the corpus's read-side spelling, `third_party/serialize.py/conformance/string.txt:121`; this card's contract also uses it on write). These are the conformance corpus's tokens, and they are what the referee scores. docs/PACKET-WIRE-ALGORITHM.md §3 END says only `REFUSE`, and docs/SPEC.md §5.1 says only "refused" for these rows; SPEC §5.1 row 10's recommended `out_of_range` (read) and `invalid_value` (write), which it names for compressed and ranged floats, are not what the referee accepts.
- `p02Decode` reads the fields LSB-first from `in` as one packet, in stream order: a read past the end is `"past_end"`; after the last field, a whole byte left over is `"trailing_data"` and a nonzero unused bit in the final byte is `"nonzero_padding"`. On success it returns one value per width and `bits` = the sum of the widths. (A width outside [1,64] must also refuse with one of these tokens; the referee sends none.)
- `p02Encode` refuses with `"value_out_of_range"` when `len(values) != len(widths)`, a width is outside [1,64], or a value does not fit its width (`value >= 2^N` for N < 64). Otherwise it packs the values LSB-first, low 32 bits first in a field wider than 32, zero-pads the final byte, and returns `out` of `(bits + 7) / 8` bytes with `bits` = the sum of the widths.

The decimal trial input may exceed uint64. For a value of 2^64 the standalone driver returns value_out_of_range before it calls p02Encode. The Go functions accept uint64 and check every representable input against its declared field width. Values one past widths 33 through 63 reach the Go functions. A whole trailing byte refuses regardless of its contents.

## Rendered template call surface

The referee also renders the slot template and shared foundation into the same Go package, exactly as the test module substitutes the package name. Provide the following helpers in the slot template. All write helpers return an error and all read helpers return a value and an error.

- `p02WriteBits(w *BitWriter, value uint64, n int) error`, and `p02ReadBits(r *BitReader, n int) (uint64, error)`
- `p02WriteUint(w *BitWriter, value uint64, n int) error`, and `p02ReadUint(r *BitReader, n int) (uint64, error)`
- `p02WriteInt(w *BitWriter, value int64, n int) error`, and `p02ReadInt(r *BitReader, n int) (int64, error)`
- `p02WriteBool(w *BitWriter, value bool) error`, and `p02ReadBool(r *BitReader) (bool, error)`

Widths of bare integers are 8, 16, 32 or 64. The driver can stream several calls through one writer or reader in declaration order. It observes the bit count before finishing a write. It checks the exact error types named in the task. The standalone driver also checks the decode bit count and exact refusal names on other width vectors.

## PUBLIC TEXT

Describe the technical change only; never name people, hosts or internal tools. Open no PR; never rebase or force-push.

## REPORT

Give the red line at base, the full `DONE-WHEN` output and exit code at head, and `git diff --stat`. The files changed are exactly those in PATHS.
