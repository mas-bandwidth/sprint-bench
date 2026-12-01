---
language: odin
feature: strings and bytes
slot: p06-strings-bytes
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-32cb440a-7f05-4e0d-8bbb-b2ed044220b4
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_p06-strings-bytes.go, internal/codegen/odin/runtime/slot_p06-strings-bytes.odin, internal/codegen/odin/slot_p06-strings-bytes_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P06StringsBytes(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_P06StringsBytes(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=p06-strings-bytes surface=packet wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (p06-strings-bytes: strings bytes).
- Spec: docs/SPEC.md §4.3, §5; PACKET-WIRE-ALGORITHM §1.3, §2.4, §3.3, §3.6.
- string(N)/bytes(N): PUT_RANGED(length,0,N) then PUT_BYTES with ALIGN inside the primitive; length 0 still aligns.
- Bulk [N]uint8 only at a proven byte boundary; counted arrays never bulk.
- Read: length outside [0,N] refuses; string then interior-0x00 check, then UTF-8 Table 3-7 (overlongs, surrogates, >10FFFF, 0xFE/0xFF refuse). bytes: neither check.
- Tail past used length never rewritten.
- At BASE, Generate emits the foundation skeleton and the slot hook returns only error. Exercise an IR-driven helper from the slot test when checking generated code. The trial compiles the slot runtime directly.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_p06-strings-bytes.go`: `emitStringsBytes(u *ir.Unit) error` — emit this construct for the generated Odin surface.
  2. `internal/codegen/odin/runtime/slot_p06-strings-bytes.odin`: the pre-wired entry point (`run_p06`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/odin/runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_p06-strings-bytes_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): examples/Wire.schema; testdata/wire/chat.bin/.bits; third_party/serialize.py/conformance/string.txt (a `string(15)` field: thirteen refusals and their accepting twins) and third_party/serialize.py/conformance/bytes.txt (docs/PACKET-WIRE-ALGORITHM.md §6 row 4).
  - Refusal cases:
  - interior 0x00 in used bytes
  - overlong UTF-8 0xC0 0xAF
  - length one above N
  - NegativeControl (`TestSlot_Odin_P06StringsBytesNegativeControl`): Insert 0x00 into used string bytes in temp copy; refused as interior null. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_p06-strings-bytes.odin`, the referee compiles `main.odin` calling `run_p06 :: proc() -> Packet_Error` with four command-line arguments `os.args[1..4]`: `op` (`"decode"` or `"encode"`), `layout` (`"string"` or `"bytes"`), `max_str` (decimal capacity, `1..65535`), and `hex_str` (lowercase hex of packet for `decode` or payload for `encode`).
- When `len(os.args) >= 5`, execute that observation according to `docs/PACKET-WIRE-ALGORITHM.md` (ranged length prefix `[0, max]`, `align(8)` zero-bit check on decode / zero-fill on encode, payload bytes, packet-end check), print exactly one ASCII line to stdout, and return `.None`:
  - `ok <logical_bits> <lowercase_hex>` (decoded payload hex on `decode`, encoded packet hex on `encode`), OR
  - `refuse <reason>` where `<reason>` is `length_out_of_range`, `interior_null` (NUL byte in `string`), `invalid_utf8` (ill-formed UTF-8 in `string`), or `wire` (truncated, trailing, or nonzero alignment/padding bits).
- When `len(os.args) < 5` (during `odin test`), run self-checks and return `.None` on pass.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
