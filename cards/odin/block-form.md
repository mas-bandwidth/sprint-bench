---
language: odin
feature: block form
slot: f03-block-form
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 050dfd30110b4ea280b0d1853f9f9ed9b021f4679771d65b9fcd3e39087c2254
canary: sprint-cards-262735ce-0517-4ba3-a692-d79d43ca71f0
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_f03-block-form.go, internal/codegen/odin/runtime/slot_f03-block-form.odin, internal/codegen/odin/slot_f03-block-form_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F03BlockForm(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F03BlockForm(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=f03-block-form surface=fixed wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (f03-block-form: block form).
- Spec: docs/SPEC-TABLES.md §19 (block form); the row dump is `testdata/conformance/tables/FORMAT.md`, "block/<name>.dump".
- Scope: the block form of the fixed table `PaddedFrame` of `tables/block/Padded.schema` (unit `blockdemo`, the directory `tables/block`). Its layout is `ir.Blocks(u)` of that unit: a 72-byte projection (the prologue `magic`, `build_version`, `byte_order` as three little-endian u64 at 0, 8 and 16, then `marker`, `stamp`, the `rows` triple `offset_of u64, count u32, stride u32` at 40, and `blob`), and `PaddedRow` rows at a pitch of 64 bytes, at most 64 of them. The magic is the bytes `SCHMABLK`, the build version is `ir.BuildVersion(u)` (0xbf7128181c3025bc), the byte order word is 1.
- At BASE, `Generate` emits the foundation skeleton and never calls `emitBlockForm`. The shared generator is outside PATHS. This card covers the runtime slot and the exported emitter `EmitF03Block` named below. The referee compiles the runtime file directly and calls the emitter directly. Generate integration is out of scope.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_f03-block-form.go`: `emitBlockForm(u *ir.Unit) error` — keep this hook's declared signature; it returns the error of the emitter. In the same file add the exported emitter `func EmitF03Block(u *ir.Unit) (string, error)` and call it from the slot test. For a checked unit it returns one Odin source file whose first line is `package f03blocks`. It declares the types `Block_Table :: struct { table: string, projection_size: u32 }` and `Block_Array :: struct { table: string, field: string, triple_offset: u32, stride: u32, max: u32 }` and the package-level variables `block_tables`, holding exactly one `Block_Table` for every table with a block form (`ir.Blocks(u).Tables`; `projection_size` is `Projection.Size`), and `block_arrays`, holding exactly one `Block_Array` for every out-of-line array of those tables (each `BlockLayout.Arrays` entry: the table's name, the field's name, `TripleOffset`, `Stride`, `Max`); each a slice or fixed array. A unit with no block form gets both variables empty. The referee calls `EmitF03Block` on the unit of `tables/block` and on a unit of its own (fixed tables of scalars, bools and floats with out-of-line arrays of fixed tables; every table and field name is a plain identifier), compiles each returned source with Odin as its own package and reads the two variables.
  2. `internal/codegen/odin/runtime/slot_f03-block-form.odin`: the pre-wired entry point (`run_f03`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation packet runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_f03-block-form_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): Decode testdata/wire/tables/block_padded.bin with the projection from tables/block/Padded.schema and Render.schema. Match testdata/conformance/tables/block/block_padded.dump including its trailing newline.
  - Refusal cases: truncated wire, out-of-range counts/lengths/offsets, and this construct's named refusals.
  - NegativeControl (`TestSlot_Odin_F03BlockFormNegativeControl`): Use a packed row stride instead of the declared stride in a disposable copy and detect the changed row-1 tag or ID.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_f03-block-form.odin`, the referee compiles `main.odin` calling `run_f03 :: proc() -> Packet_Error` with one UTF-8 JSON request line on stdin (`{"v":1,"slot":"f03-block-form","op":"decode","params":{"unit":"blockdemo","root":"PaddedFrame"},"input":{"bytes":"<lowercase hex>"}}` against `tables/block/Padded.schema`), expecting one JSON line on stdout and `.None` return.
- The open (§19.4, the `BlockOpen` clauses): the magic, the build version and the byte order word are exactly the ones above; the `rows` stride is 64, its count at most 64, its `offset_of` at least 72 and a multiple of 64; the used extent, the larger of 72 and `offset_of + count * 64`, rounded up to a multiple of 64, fits in the input. A longer input is accepted and the bytes past the used extent are never read.
- The row read, of the projection and of every row: a `string` or `bytes` used length (an int32 companion) lies in 0..N (`label` 15, `blob` 12); a `string`'s used bytes are well-formed UTF-8 with no zero byte (`bytes` may hold any byte); a float is finite (its exponent bits are not all ones; FORMAT.md, "A FLOAT is its IEEE-754 BIT PATTERN"). A `bool` or a presence byte reads `true` when it is not zero. Unused string tails and padding bytes are never read.
- On valid input, print `{"ok":true,"value":{"dump":"<the row dump, ending with \n>"}}` in FORMAT.md's form, exactly as `testdata/conformance/tables/block/block_padded.dump` spells its image: every field in declaration order, a float as `0x` and sixteen lowercase hex digits of its bits, a signed integer signed, a string or `bytes` as its used bytes in double quotes, every byte outside printable ASCII (and `"` and `\`) written `\x` and two lowercase hex digits, then ` len=<n>`; the `array` line carries the triple's own `offset_of`, count and stride; an absent `counter` still prints its stored value. On any open or row-read violation, print `{"ok":false,"reason":"bad_layout"}` (the trial collapses §19.4's reasons into this one; FORMAT.md: implementations do not owe a shared reason name or detection order) and return `.None`.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
