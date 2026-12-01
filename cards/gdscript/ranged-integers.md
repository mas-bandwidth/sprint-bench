---
language: gdscript
feature: ranged integers
slot: p03-ranged-int
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-de424c2f-20a1-4205-a0bb-377802b81deb
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_p03-ranged-int.go, internal/codegen/gdscript/runtime/slot_p03-ranged-int.gd, internal/codegen/gdscript/slot_p03-ranged-int_test.go
NEEDS: none
TEST: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P03RangedInt(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=/opt/nova/sdk/godot-4.7.2/Godot go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_P03RangedInt(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=p03-ranged-int surface=packet wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` (THE SLOTS, THE RUNTIME, THE HARNESS) and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the three pre-wired slot files in PATHS; touch NO shared files (`internal/codegen/gdscript/slots.go`, `codec.go`, `gdscript.go`, `runtime/schema_*.gd` and the other slots stay as they are).

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`. A refused read returns `false` with the reason latched on the reader and leaves its destination unwritten; a refused write returns `false` with the reason latched on the writer. Zero panics, zero network, no real time; tests use `t.TempDir()` and `t.Parallel()`.

THE TASK (p03-ranged-int: packet ranged integers).
- Spec: docs/SPEC.md §4.3; docs/PACKET-WIRE-ALGORITHM.md §2.1, §2.4 PUT_RANGED, §3.2 GET_RANGED.
- bits_required = 0 iff min == max, else bitlen(max - min) taken in the unsigned 64-bit domain. Write the offset unsigned(value) - unsigned(min) low group first; a read refuses iff offset > unsigned(max) - unsigned(min). Reject, never clamp. Ranges crossing zero and spans above 2^31 and 2^63 must be exact. A degenerate range reads and writes zero bits; a read on an already failed reader still refuses.

WHAT THE FOUNDATION ALREADY DOES (do not reimplement it). For every `type T` in schema file `<Base>.schema`, `Generate(u *ir.Unit) (map[string][]byte, error)` emits `<Base>.gd` (plus the `schema_*.gd` runtime beside it) containing the inner class `T` (one member per field, initialised to the field's default), and these static functions (internal/codegen/gdscript/codec.go, `emitType`):
- `NewT() -> T`
- `WriteT(w: _SchemaWriter, v: T) -> bool` writes the fields in order; `false` on a refused value.
- `_read_T(r: _SchemaReader, v: T) -> bool` reads the fields into the members of the `v` you pass in (the decoded value is `v.<field>`, e.g. `v.value`); `false` on a refusal. It does not check the packet end.
- `ReadT(r, v) -> bool` is `_read_T(r, v) and r.read_end()`; `EncodeT(v) -> PackedByteArray` (empty on refusal); `DecodeT(bytes) -> T` (null on refusal).
`_SchemaReader` is `runtime/schema_bit_reader.gd` (`bit_index`, `failed`, `reason`, `refuse(why)`, `read_bits(n)`, `read_int64(min, max)`, `read_end()`, static `ult`, `sub64`, `add64`, `bit_length`); `_SchemaWriter` is `runtime/schema_bit_writer.gd` (`bit_index`, `failed`, `misuse(why) -> bool`, `write_bits(v, n)`, `write_int64(v, min, max)`, `finish() -> PackedByteArray`). A field's code comes from the `FieldCodec` (codec.go) registered under its construct key; every ranged integer field (`intN`/`uintN` with `| min = .., max = ..`) has key `int-ranged`, which routes to this slot. Until this slot answers a carrier, `Generate` refuses any unit with a ranged field.

Hooks to fill in:
1. `internal/codegen/gdscript/slot_p03-ranged-int.go`: `slotP03RangedInt() (*Carrier, error)` returns `&Carrier{Codecs: map[string]FieldCodec{"int-ranged": ...}}`. The codec's `Type` is `"int"`; `Default` and `Zero` render the field's declared default (`f.DefInt` when `f.HasDefault`) and `0` with `IntLit`; `Read` emits statements that read into `t` and commit with `ReadCommit(m, target, ind)`; `Write` emits statements that `return w.misuse(...)` for a non-int, and `return false` when the ranged write refuses. The bounds are `f.IntMin` / `f.IntMax` (`*big.Int`); render them with `IntLit`. A uint64 range whose bounds pass 2^63 - 1 is held as its 64-bit pattern, so compare such values unsigned (`_SchemaReader.ult`).
2. `internal/codegen/gdscript/runtime/slot_p03-ranged-int.gd`: `status()` returns `_SchemaResult.ok()`. `runtime/schema_result.gd` has exactly three constructors, `ok(v = null)`, `refused(why)` and `invalid(why)` (status constants `OK`, `REFUSED`, `INVALID_VALUE`); there is no `err`. Keep the other hook signatures (`vector_ops`, `load_field`, `save_field`, `surface`) as they are; `vector_ops()` may stay `{}` (the `int_relative` serialize operation is not part of this card's gate or referee).
3. `internal/codegen/gdscript/slot_p03-ranged-int_test.go` (build tag `schema_leg_gdscript`): replace both failing bodies. Write schema files into `t.TempDir()`, check them with `unitFromDir(t, dir)` (foundation_test.go), call `Generate`, and run a `main.gd` (`extends SceneTree`, calls `quit(0)`) through `gdscriptrun.Run(t, files, main, inputs)` (internal/codegen/gdscript/gdscriptrun); read its stdout with `gdscriptrun.Lines`. Inputs passed in `inputs` are read in Godot as `res://inputs/<name>`. Fixtures are read from the repository (`../../../testdata/wire/...` from the package directory), and expected values come from the vectors below, never from the implementation.

Public vectors (all ranged-only; nothing here needs another slot):
- `testdata/wire/bench_ints.bin` (14 bytes; `testdata/wire/bench_ints.bits` holds `110`) is the golden of the declaration below. Its schema file is not in this tree, so the declaration is reproduced here; put it in a schema your test writes to `t.TempDir()`. Every field is a ranged int, so it needs no other slot.
  ```
  package bench

  type BenchInts
  {
      f0 int32 | min = -100, max = 100
      f1 int32 | min = 0, max = 65535
      f2 int32 | min = -1000000, max = 1000000
      f3 int32 | min = 0, max = 3
      f4 int32 | min = -15, max = 15
      f5 int32 | min = 0, max = 1000
      f6 int32 | min = -2048, max = 2047
      f7 int32 | min = 0, max = 255
      f8 int32 | min = -600000, max = 600000
      f9 int32 | min = 0, max = 100
  }
  ```
  Field widths are 8, 16, 21, 2, 5, 10, 12, 8, 21 and 7 bits (110 in all, packed LSB-first in declaration order). Decoding the golden must give exactly f0=-37, f1=12345, f2=987654, f3=2, f4=-15, f5=777, f6=-2048, f7=200, f8=-543210, f9=99, and writing those values must reproduce the 14 bytes exactly. Assert each field value, not only the bytes.
- Defaults. A field with no `= <default>` starts at 0, so the checker refuses a ranged field whose range excludes 0 unless it declares an in-range default. Declare one whenever `min > 0` or `max < 0`; use the in-range value nearest 0 (`min` when `min > 0`, `max` when `max < 0`), which is what the referee's generated schemas use. Example: `value int64 = 5 | min = 5, max = 9`.
- Do not generate `examples/Types.schema` or `examples/Degenerate.schema` for this card: they use constructs owned by slots that have not landed at this base and are refused. Write small ranged-only schemas in the test instead (a shifted signed range, a range crossing zero with a span above 2^31, a full 64-bit span, and a singleton `min == max` that consumes zero bits).
- In `TestSlot_GDScript_P03RangedInt`, decode `bench_ints.bin` with the generated `_read_BenchInts(r, v)` then `r.read_end()`, print and assert all ten field values and `r.bit_index == 110`, then write them back with `WriteBenchInts` and assert `w.finish()` equals the golden bytes and `w.bit_index == 110`.
- Also generate a unit with one single-field type per row below (`type <Name> { value int64 = <default> | min = <min>, max = <max> }`) and assert each through `Write<Name>` (bytes from `w.finish()` as lowercase hex, bits from `w.bit_index`) and `_read_<Name>` + `read_end()` (value `v.value`, bits `r.bit_index`):

  | min | max | value | hex | bits |
  |---|---|---|---|---|
  | -9223372036854775808 | 9223372036854775807 | 0 | `0000000000000080` | 64 |
  | -9223372036854775808 | 9223372036854775807 | -1 | `ffffffffffffff7f` | 64 |
  | -3000000000 | 3000000000 | 1 | `015ed0b200` | 33 |
  | 10 | 13 | 12 | `02` | 2 |
  | -1 | -1 | -1 | (empty) | 0 |
  | -40000 | 40000 | -40000 | `000000` | 17 |
  | -40000 | 40000 | 40000 | `803801` | 17 |
- Refusals, each asserted by the boolean result and the latched `reason`: reading `813801` as [-40000, 40000] (offset 80001 > span 80000) fails `_read_` with `value_out_of_range`; reading `0f` as [10, 13] (2 bits, then set padding) passes `_read_` but fails `read_end()` with `nonzero_padding`; reading `00` as [-1, -1] fails `read_end()` with `trailing_data`; reading `0000` as [-3000000000, 3000000000] fails `_read_` with `past_end`; writing 9 or 14 as [10, 13] returns `false` from `Write<Name>` with `w.failed` set; reading through a reader already failed by an earlier refusal returns `false` even for a zero-bit range.
- `TestSlot_GDScript_P03RangedIntNegativeControl`: copy `bench_ints.bin` into `t.TempDir()`, set its first byte to `0xff` (field f0's offset becomes 255 > span 200), and require the generated `_read_BenchInts` to refuse it with `value_out_of_range`.

TRIAL DRIVER CONTRACT (TRUSTED DRIVER SURFACE). The referee builds `./cmd/schema` with `-tags schema_leg_gdscript`, writes `unit/Trial.schema` containing one type `type R_0_1 { value int64 = <default> | min = <min>, max = <max> }` (default = the in-range value nearest zero) for each case's bounds, runs `schema generate --lang gdscript --out emitted unit`, and under headless Godot 4.7.2 preloads `res://Trial.gd`, `res://schema_bit_reader.gd` and `res://schema_bit_writer.gd`. Decode: `var v = Trial.NewR_0_1()`, `Trial._read_R_0_1(r, v)` must return `true`, then `r.bit_index` is the bit count, `r.read_end()` must return `true`, and `v.value` is the integer; `false` from either call is a wire refusal. Encode: set `v.value`, `Trial.WriteR_0_1(w, v)` must return `true`, then `w.bit_index` and `w.finish()` are the bits and bytes; `false` is a range refusal. Bounds span all of int64, including singletons (`min == max`, zero bits).

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
