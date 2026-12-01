---
language: zig
feature: strings and bytes
slot: p06-strings-bytes
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-d9c8e0d0-0884-4f3e-b333-6c923c142464
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_p06-strings-bytes.go, internal/codegen/zig/runtime/slot_p06-strings-bytes.zig, internal/codegen/zig/slot_p06-strings-bytes_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P06StringsBytes(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_P06StringsBytes(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=p06-strings-bytes surface=packet wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (p06-strings-bytes: strings bytes).
- Spec: docs/SPEC.md §4.3, §5; PACKET-WIRE-ALGORITHM §1.3, §2.4, §3.3, §3.6.
- string(N)/bytes(N): PUT_RANGED(length,0,N) then PUT_BYTES with ALIGN inside the primitive; length 0 still aligns.
- Bulk [N]uint8 only at a proven byte boundary; counted arrays never bulk.
- Read: length outside [0,N] refuses; string then interior-0x00 check, then UTF-8 Table 3-7 (overlongs, surrogates, >10FFFF, 0xFE/0xFF refuse). bytes: neither check.
- Tail past used length never rewritten.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_p06-strings-bytes.go`: `emitStringsBytes(u *ir.Unit) error` — emit this construct for the generated Zig surface.
  2. `internal/codegen/zig/runtime/slot_p06-strings-bytes.zig`: the pre-wired entry point (`pub fn run`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/zig/runtime.
- Shared corpus vectors to execute via `Run` (zig test) in `slot_p06-strings-bytes_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): examples/Wire.schema; testdata/wire/chat.bin/.bits; third_party/serialize.py/conformance/string.txt (a `string(15)` field: thirteen refusals and their accepting twins) and third_party/serialize.py/conformance/bytes.txt (docs/PACKET-WIRE-ALGORITHM.md §6 row 4).
  - Refusal cases:
  - interior 0x00 in used bytes
  - overlong UTF-8 0xC0 0xAF
  - length one above N
  - NegativeControl (`TestSlot_Zig_P06StringsBytesNegativeControl`): Insert 0x00 into used string bytes in temp copy; refused as interior null. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_p06-strings-bytes.zig`, the referee compiles `main.zig` calling `slot_p06-strings-bytes.zig`'s `pub fn run()` with environment variables `P06_OP` (`"decode"` or `"encode"`), `P06_LAYOUT` (`"string"` or `"bytes"`), `P06_MAX` (decimal capacity, `1..65535`), and `P06_HEX` (lowercase hex of packet for `decode` or payload for `encode`).
- When `P06_OP` is set in the environment, execute that single observation according to `docs/PACKET-WIRE-ALGORITHM.md` (ranged length prefix `[0, max]`, `align(8)` zero-bit check on decode / zero-fill on encode, payload bytes, packet-end check) and print exactly one ASCII line to stdout:
  - `ok <logical_bits> <lowercase_hex>` (where `<lowercase_hex>` is the decoded payload bytes on `decode`, or the encoded packet bytes on `encode`), OR
  - `refuse <reason>` where `<reason>` is `length_out_of_range`, `interior_null` (NUL byte in `string`), `invalid_utf8` (ill-formed UTF-8 in `string`), or `wire` (truncated, trailing, or nonzero alignment/padding bits).
- When `P06_OP` is unset (during `zig test`), run self-checks and return `void`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
