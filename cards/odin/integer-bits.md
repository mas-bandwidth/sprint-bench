---
language: odin
feature: integer bits
slot: p02-int-bits
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: aac7d53718670b408e1cbe6dd769ad4bd3cd45691a6e04f6eae0a7e8d3d18279
canary: sprint-cards-1520218e-6633-4863-a2b6-9e7c10389f6a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_p02-int-bits.go, internal/codegen/odin/runtime/slot_p02-int-bits.odin, internal/codegen/odin/slot_p02-int-bits_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P02IntBits(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P02IntBits(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=p02-int-bits surface=packet wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (p02-int-bits: int bits).
- Spec: docs/SPEC.md §4.3, §4.6; PACKET-WIRE-ALGORITHM §1.1, §1.4, §2.4.
- bits(N): PUT_VALUE(value,N), N in [1,64]; wider than 32 splits low-32 first.
- bare intN/uintN: exactly N raw bits; signed casts to same-width unsigned first (sign-extension corrupts).
- bool: one bit. Exhaustion mid-field refuses (bits_read+n <= 8*num_bytes checked first).
- PUT_BITS/GET_BITS width is [1,32]; degenerate widths emit no call.
- At BASE, Generate emits the foundation skeleton and the slot hook returns only error. Exercise an IR-driven helper from the slot test when checking generated code. The trial compiles the slot runtime directly.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_p02-int-bits.go`: `emitIntBits(u *ir.Unit) error` — emit this construct for the generated Odin surface.
  2. `internal/codegen/odin/runtime/slot_p02-int-bits.odin`: the pre-wired entry point (`run_p02`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/odin/runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_p02-int-bits_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): examples/Wire.schema (bits 9/33/64); testdata/wire/probebits.bin/.bits (the `ProbeBits` type in examples/Wire.schema); testdata/wire/bench_bits.bin/.bits.
  - `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order, a group wider than 32 bits low 32 bits first. Decoding it must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values must reproduce the 20 bytes. Assert each field value, not only the bytes.
  - Refusal cases:
  - truncated final byte
  - write value not fitting declared width
  - NegativeControl (`TestSlot_Odin_P02IntBitsNegativeControl`): Truncate probebits by one byte in temp copy; reads past the end must refuse. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_p02-int-bits.odin`, the referee compiles `main.odin` calling `run_p02 :: proc() -> Packet_Error` with one JSON request line on stdin (`params.schema.fields` listing ordered objects with string fields `name`, `kind` (`bits` or `uint`), and `width` (decimal string). For example, `{"name":"n","kind":"bits","width":"5"}` encodes the decimal input `{"n":"17"}` as byte `11` with 5 logical bits), expecting one JSON line on stdout and `.None` return.
- On `decode`, unpack `input.bytes` LSB-first, verify exact byte length and zero high padding bits (`{"ok":false,"reason":"wire"}`), and print `{"ok":true,"value":{<name>:"<unsigned dec>",...}}`. On `encode`, validate each unsigned decimal field in `input` (`{"ok":false,"reason":"range"}`), pack LSB-first, and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":<total_bits>}}`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
