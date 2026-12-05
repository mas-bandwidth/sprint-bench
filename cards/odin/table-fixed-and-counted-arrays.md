---
language: odin
feature: table fixed and counted arrays
slot: t07-table-fixed-counted-arrays
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
revision: 2
cases_sha256: 3badf5c14c9d20a5bceaa256758f50b3eeff9a52318da2cb336264b270c685eb
canary: sprint-cards-42ce05ae-bb65-4ff6-ae3a-c518985f25f4
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_t07-table-fixed-counted-arrays.go, internal/codegen/odin/runtime/slot_t07-table-fixed-counted-arrays.odin, internal/codegen/odin/slot_t07-table-fixed-counted-arrays_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_T07TableFixedCountedArrays(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=t07-table-fixed-counted-arrays surface=table wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

THE REPOSITORY. mas-bandwidth/schema at exact commit d636f55229b9fd50b23d5ec573b9b0f99f6a6357 (trial-clean/odin). Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Use Packet_Error from runtime/packet.odin. A range check returns .Out_Of_Range, a short packet read returns .Exhausted, and malformed framing returns .Refused. Use the named text/float errors for those field checks and the transport reason strings specified below; zero panics, zero network, t.TempDir() + t.Parallel().

THE TASK (t07-table-fixed-counted-arrays: table fixed counted arrays).
- Spec: docs/SPEC-TABLES.md §3 (the Form-1 wire; array elements), §4 (the one read), §5 (field ids), §22.1–§22.2.1 (the write).
- Scope: the table `Basket` of `tables/t07pilot/Basket.schema` (`items [2..4]int32`, `slots [3]int16`, `label int32 = 1`) in the variable (Form-1) table form. Unions, pointers and the node table belong to other slots and are not needed here.
- On the Form-1 wire a fixed `[N]T` and a counted `[Min..N]T` array are both kind `14`: `L`, the element kind byte, the element count, then the elements (§22.2.1). A fixed array has no separate count in native storage. The count is judged against the declared shape before any element is read: a counted array's count lies in Min..N, a fixed array's count does not exceed N.
- A read starts from a fresh table. A fixed array whose file carries fewer than N elements keeps its tail at the defaults (§3, array elements). A field absent from the file reads at its birth value: `items` as its minimum count of zeros, `slots` as zeros, `label` as its declared default. A field stored at its birth value still reads. A structurally valid field whose id the table does not declare (an unknown field) is skipped by its length and the rest of the file reads (§4); it is never refused.
- At this BASE, `internal/codegen/odin/odin.go` defines `Generate`, which emits a skeleton and never calls `emitTableFixedCountedArrays`. The shared generator is outside PATHS. This card covers the runtime slot and the exported emitter `EmitT07Arrays` named below. The referee compiles the runtime file directly and calls the emitter directly. Generate integration is out of scope.
- Hooks to fill in:
  1. `internal/codegen/odin/slot_t07-table-fixed-counted-arrays.go`: `emitTableFixedCountedArrays(u *ir.Unit) error` — keep this hook’s declared signature; it returns the error of the emitter. In the same file add the exported emitter `func EmitT07Arrays(u *ir.Unit) (string, error)` and call it from the slot test. For a checked unit it returns one Odin source file whose first line is `package t07arrays`. It declares the type `Array_Shape :: struct { table: string, field: string, min: u32, max: u32, fixed: bool }` and the package-level variable `array_shapes`, a slice or fixed array of `Array_Shape` holding exactly one element for every field, of every table of the unit (`u.Files[i].Tables`), that is declared as a fixed array `[N]T` (`ir.ArrayFixed` with no `KeyEnum`) or a counted array `[Min..N]T` or `[..N]T` (`ir.ArrayCounted`): `table` and `field` are the declared table and field names, `min` is Min (0 for `[..N]T`, N for a fixed array), `max` is N, `fixed` is true for `[N]T`. A field of any other shape gets no element. The referee calls `EmitT07Arrays` on the unit of `tables/t07pilot` and on a unit of its own (tables of integer scalars and of such arrays; every table and field name is a plain identifier), compiles the returned source with Odin as its own package and reads `array_shapes`.
  2. `internal/codegen/odin/runtime/slot_t07-table-fixed-counted-arrays.odin`: the pre-wired entry point (`run_t07`, exactly as the stub names it) — implement the runtime surface for this construct over the foundation runtime in internal/codegen/odin/runtime.
- Shared corpus vectors to execute via `Run` (odin test) in `slot_t07-table-fixed-counted-arrays_test.go`:
  - Positive round-trip (decode -> verify fields -> re-encode byte-identical): the Basket unit of tables/t07pilot/Basket.schema, at each count bound and with values of your own. Public vector: the Basket `{"items":[111,222],"slots":[5,-6,7],"label":9}` is the Form-1 file `01010e0a04026f000000de000000020e0803030500faff0700030409000000006f2c414fbf84783e4656eeb16b2e8ce63d62cb8fecfcf7390300000000000000`.
  - Refusal cases:
  - count max+1, with all max+1 elements present (`count_over_bound`)
  - fixed array truncated one element: the count stays N and the body holds N-1 elements (`wire_damaged`)
  - NegativeControl (`TestSlot_Odin_T07TableFixedCountedArraysNegativeControl`): Set count to max+1 in temp copy; refused before iterating. Do it in a `t.TempDir()` copy and require failure.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE).
- In `internal/codegen/odin/runtime/slot_t07-table-fixed-counted-arrays.odin`, the referee compiles `main.odin` calling `run_t07 :: proc() -> Packet_Error` with one UTF-8 JSON request line on stdin, `{"v":1,"slot":"t07-table-fixed-counted-arrays","op":"decode"|"encode","params":{"unit":"t07pilot","root":"Basket"},"input":...}` (the unit of `tables/t07pilot/Basket.schema`), expecting one JSON response line on stdout and `.None` return.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (`SPEC-TABLES` §§2–4) and print `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` on decode; all three fields in declaration order, `label` and every element a JSON number, `items` holding its live elements and `slots` all three).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding fields matching their §22.2 default/empty condition: `items` at its born state of exactly Min zeros, `slots` when every element is zero, `label` at its declared default; a `slots` input of fewer than 3 elements is padded with zeros, §16.2) and print `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, print `{"ok":false,"reason":"<class>"}` and return `.None`. On `decode`: `count_over_bound` for a wire count outside the declared shape in an otherwise well-formed file (`items` below 2 or above 4, `slots` above 3); `wire_damaged` for damaged framing (a truncated file, a length or a count its body cannot hold, bytes left over inside a length, a non-minimal LEB128, bytes between the root's terminator and the id table). On `encode`: `invalid_value` for a value outside the declared shape (§22.2): `items` with fewer than 2 or more than 4 elements, `slots` with more than 3, an element or `label` outside its integer type. Every refused input of the referee has exactly one of these faults.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
