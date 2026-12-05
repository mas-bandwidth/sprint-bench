---
language: zig
feature: integer bits
slot: p02-int-bits
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
revision: 3
cases_sha256: aac7d53718670b408e1cbe6dd769ad4bd3cd45691a6e04f6eae0a7e8d3d18279
canary: sprint-cards-4a87f311-737f-4497-a4bf-22fca64017de
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_p02-int-bits.go, internal/codegen/zig/runtime/slot_p02-int-bits.zig, internal/codegen/zig/slot_p02-int-bits_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P02IntBits(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P02IntBits(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=p02-int-bits surface=packet wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (p02-int-bits: int bits).
- Spec: docs/SPEC.md §4.3, §4.6; PACKET-WIRE-ALGORITHM §1.1, §1.4, §2.4.
- bits(N): PUT_VALUE(value,N), N in [1,64]; wider than 32 splits low-32 first.
- bare intN/uintN: exactly N raw bits; signed casts to same-width unsigned first (sign-extension corrupts).
- bool: one bit. Exhaustion mid-field refuses (bits_read+n <= 8*num_bytes checked first).
- PUT_BITS/GET_BITS width is [1,32]; degenerate widths emit no call.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_p02-int-bits.go`: `emitIntBits(u *ir.Unit) error` — emit this construct for the generated Zig surface.
  2. `internal/codegen/zig/runtime/slot_p02-int-bits.zig`: the pre-wired entry point (`pub fn run`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/zig/runtime.
- Shared corpus vectors to execute via `Run` (zig test) in `slot_p02-int-bits_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): examples/Wire.schema (bits 9/33/64); testdata/wire/probebits.bin/.bits (the `ProbeBits` type in examples/Wire.schema); testdata/wire/bench_bits.bin/.bits.
  - `testdata/wire/bench_bits.bin` (20 bytes; `testdata/wire/bench_bits.bits` holds `156`) is the golden of this declaration, whose schema file is not in this tree: `type BenchBits { b7 bits(7); b13 bits(13); b23 bits(23); b3 bits(3); b32 bits(32); b11 bits(11); b19 bits(19); b48 bits(48) }` (one field per line in a real schema), packed LSB-first in declaration order, a group wider than 32 bits low 32 bits first. Decoding it must give exactly b7=97, b13=5000, b23=1234567, b3=5, b32=3735928559, b11=1024, b19=333333, b48=280223976814164, and writing those values must reproduce the 20 bytes. Assert each field value, not only the bytes.
  - Refusal cases:
  - truncated final byte
  - write value not fitting declared width
  - NegativeControl (`TestSlot_Zig_P02IntBitsNegativeControl`): Truncate probebits by one byte in temp copy; reads past the end must refuse. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_p02-int-bits.zig`, the referee compiles `pub fn main() !void { try @import("slot_p02-int-bits.zig").run(); }` and feeds one UTF-8 JSON request line on stdin (`{"v":1,"slot":"p02-int-bits","op":"decode"|"encode","params":{"schema":{"type":"ProbeBits","fields":[{"name":...,"kind":...,"width":"<dec>"},...]}},"input":...}`), expecting one JSON line on stdout.
- On `decode`, parse `input.bytes` (lowercase hex), read each field width in LSB-first bit order, verify exact byte count and zero high padding bits (`{"ok":false,"reason":"wire"}` on mismatch), and print `{"ok":true,"value":{<name>:"<unsigned dec>",...}}`. On `encode`, parse each decimal field in `input` (`{"ok":false,"reason":"range"}` if outside `width` bits), pack LSB-first, and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":<total_bits>}}`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
