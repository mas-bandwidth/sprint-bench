---
language: zig
feature: table fixed and counted arrays
slot: t07-table-fixed-counted-arrays
base: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 3badf5c14c9d20a5bceaa256758f50b3eeff9a52318da2cb336264b270c685eb
canary: sprint-cards-c7f138c6-f88f-43ae-8801-ec71d1e2c29a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: e5cd8c88a2265139e890ded32ccb7a58a1e231d3
PATHS: internal/codegen/zig/slot_t07-table-fixed-counted-arrays.go, internal/codegen/zig/runtime/slot_t07-table-fixed-counted-arrays.zig, internal/codegen/zig/slot_t07-table-fixed-counted-arrays_test.go
NEEDS: none
TEST: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/zig/
DONE-WHEN: go test -tags schema_leg_zig -v -count=1 -run "^TestSlot_Zig_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/zig/
TAGS: lang=zig slot=t07-table-fixed-counted-arrays surface=table wave=1 base_sha=e5cd8c88a2265139e890ded32ccb7a58a1e231d3

THE REPOSITORY. mas-bandwidth/schema at exact commit e5cd8c88a2265139e890ded32ccb7a58a1e231d3 (trial-clean/zig). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Corrupt/truncated wire -> Refused; out-of-contract value -> InvalidValue; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (t07-table-fixed-counted-arrays: table fixed counted arrays).
- Spec: docs/SPEC-TABLES.md §3 (the Form-1 wire; array elements), §4 (the one read), §5 (field ids), §22.1–§22.2.1 (the write).
- Scope: the table `Basket` of `tables/t07pilot/Basket.schema` (`items [2..4]int32`, `slots [3]int16`, `label int32 = 1`) in the variable (Form-1) table form. Unions, pointers and the node table belong to other slots and are not needed here.
- On the Form-1 wire a fixed `[N]T` and a counted `[Min..N]T` array are both kind `14`: `L`, the element kind byte, the element count, then the elements (§22.2.1). The count is judged against the declared shape before any element is read: a counted array's count lies in Min..N, a fixed array's count does not exceed N.
- A read starts from a fresh table. A fixed array whose file carries fewer than N elements keeps its tail at the defaults (§3, array elements). A field absent from the file reads at its birth value: `items` as its minimum count of zeros, `slots` as zeros, `label` as its declared default. A field stored at its birth value still reads. A structurally valid field whose id the table does not declare (an unknown field) is skipped by its length and the rest of the file reads (§4); it is never refused.
- At this BASE, `internal/codegen/zig/zig.go` defines `Generate`, which emits a skeleton and never calls `emitTableFixedCountedArrays`. The shared generator is outside PATHS. This card covers the runtime slot and the exported emitter `EmitT07Arrays` named below. The referee compiles the runtime file directly and calls the emitter directly. Generate integration is out of scope.
- Hooks to fill in:
  1. `internal/codegen/zig/slot_t07-table-fixed-counted-arrays.go`: `emitTableFixedCountedArrays(u *ir.Unit) error` — keep this hook's declared signature; it returns the error of the emitter. In the same file add the exported emitter `func EmitT07Arrays(u *ir.Unit) (string, error)` and call it from the slot test. For a checked unit it returns one Zig source file. For every table of the unit (`u.Files[i].Tables`) and every field of it declared as a fixed array `[N]T` (`ir.ArrayFixed` with no `KeyEnum`) or a counted array `[Min..N]T` or `[..N]T` (`ir.ArrayCounted`), the source declares `pub const <Table> = struct { pub const <field> = struct { pub const min: u32 = <Min; 0 for [..N]T; N for a fixed array>; pub const max: u32 = <N>; pub const fixed: bool = <true for [N]T>; }; };`, one struct per table holding one struct per array field. A field of any other shape gets no declaration. The referee calls `EmitT07Arrays` on the unit of `tables/t07pilot` and on a unit of its own (tables of integer scalars and of such arrays; every table and field name is a plain identifier), compiles the returned source with Zig and reads the constants.
  2. `internal/codegen/zig/runtime/slot_t07-table-fixed-counted-arrays.zig`: the pre-wired entry point (`pub fn run`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/zig/runtime.
- Shared corpus vectors to execute via `Run` (zig test) in `slot_t07-table-fixed-counted-arrays_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): the Basket unit of tables/t07pilot/Basket.schema, at each count bound and with values of your own. Public vector: the Basket `{"items":[111,222],"slots":[5,-6,7],"label":9}` is the Form-1 file `01010e0a04026f000000de000000020e0803030500faff0700030409000000006f2c414fbf84783e4656eeb16b2e8ce63d62cb8fecfcf7390300000000000000`.
  - Refusal cases:
  - count max+1, with all max+1 elements present (`count_over_bound`)
  - fixed array truncated one element: the count stays N and the body holds N-1 elements (`wire_damaged`)
  - NegativeControl (`TestSlot_Zig_T07TableFixedCountedArraysNegativeControl`): Set count to max+1 in temp copy; refused before iterating. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/zig/runtime/slot_t07-table-fixed-counted-arrays.zig`, the referee compiles `pub fn main() !void { try @import("slot_t07-table-fixed-counted-arrays.zig").run(); }` (`zig build-exe main.zig -lc -O ReleaseSafe`) and feeds one UTF-8 JSON request line on stdin, `{"v":1,"slot":"t07-table-fixed-counted-arrays","op":"decode"|"encode","params":{"unit":"t07pilot","root":"Basket"},"input":...}` (the unit of `tables/t07pilot/Basket.schema`), expecting one JSON response line on stdout.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (`SPEC-TABLES` §§2–4) and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` on decode; all three fields in declaration order, `label` and every element a JSON number, `items` holding its live elements and `slots` all three).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding fields matching their §22.2 default/empty condition: `items` at its born state of exactly Min zeros, `slots` when every element is zero, `label` at its declared default; a `slots` input of fewer than 3 elements is padded with zeros, §16.2) and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, print `{"ok":false,"reason":"<class>"}`. On `decode`: `count_over_bound` for a wire count outside the declared shape in an otherwise well-formed file (`items` below 2 or above 4, `slots` above 3); `wire_damaged` for damaged framing (a truncated file, a length or a count its body cannot hold, bytes left over inside a length, a non-minimal LEB128, bytes between the root's terminator and the id table). On `encode`: `invalid_value` for a value outside the declared shape (§22.2): `items` with fewer than 2 or more than 4 elements, `slots` with more than 3, an element or `label` outside its integer type. Every refused input of the referee has exactly one of these faults.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
