## kotlin/table-pointer-lists — revision 2

**Root cause.** The brief asks for a generator (list-of-pointer traversal emitted from the checked
`ir.Unit`, compiler-computed ids and layout kept from the IR), but the trial built one unit,
`tables/lists/Shared.schema`, and all six shared cases were `listdemo`/`Album` values. A codec with
`Album` and `Photo` written in by hand, behind a hook that only claims the tables, passed every
case. The six cases also never reached what the brief names:

- no null list slot, no null or absent `cover`, no empty `photos`, no field at its default, so
  elision on write and default materialisation on read were unscored;
- every value had exactly one shared node, always the first record, so a codec that used the
  node-table record number as the `&node` label passed;
- both refusals (an index past the node table and a truncated trailer) were met by any decoder
  that turns an exception into `wire_damaged`; none of the frame, id-table, LEB128, node-table or
  pointer-graph validation the brief asks for was scored, and nothing checked that a valid
  unknown field is skipped;
- the brief named one refusal class, so a reader's out-of-range refusal and a writer's
  out-of-domain refusal could not be told apart.

The third shared input, `fuzz-vectors/pointer_index_past_table.bin`, is a `graphdemo` Scene wire,
and the brief did not say so.

**The fix.**

- Driver: the Kotlin trial for this slot also generates and compiles a second unit the referee
  supplies, `scoring/jvm/t09/Gallery.schema` (package `gallery`, root `Board`): a pointer field
  declared before the lists, two `[]*T` fields in one table, a node that points onward, and
  integer fields with declared defaults and a declared range (`scoring/tools/trial_jvm.py`,
  `recipe`, plus the build loop accepting a unit given as text). Nothing else under `scoring/`
  changes.
- Brief: the trial contract says that each unit is compiled into its own jar, that `params.unit`
  and `params.root` select the unit and root, and what the second unit may hold (without its
  names); that a valid unknown field is skipped on decode; and which class each refusal takes:
  `out_of_range` for a decoded integer outside its declared range (SPEC-TABLES §4),
  `wire_damaged` for damage (§3, §3.1, §4, §6.5), `invalid_value` for an encode value outside
  its declared range (§22.2). The shared-input line says what the fuzz vector is. The completion sentence names what BASE has: there is no `ir.Table` type; `ir.File.Tables` holds `*ir.Struct` pointers, and the Kotlin `Generate` checks `feature.Output.Complete` (a `[]ir.Decl`) by that same pointer.
- Ledger: the card has its own, `scoring/cases/kotlin/t09-table-pointer-lists.jsonl`, 46 cases:
  the six shared cases unchanged, then 21 on `listdemo` and 19 on `gallery`. Decode and encode of
  values with two shared nodes whose labels differ from their record numbers, a null slot, a null
  cover, an empty list, an all-default shared node, an empty root, zero-valued and
  default-valued fields, a node reached through a list whose onward pointer is numbered before
  the next slot, and an encode whose labels are not 1..n; decodes of a record that omits fields
  and of root and record unknown fields; twelve `wire_damaged` decodes (a byte before the id
  table, a non-minimal index, an unreachable record, the node-table field not last, a repeated
  field, an id table out of first-use order, a node count the records do not match, index 1 under
  a non-root target, a cycle, a record of the wrong declared type, an index past the table in the
  second list, plus the shared two); two `out_of_range` decodes and two `invalid_value` encodes on
  the ranged field. The shared ledger is unchanged.

**What it voids.** Every result for kotlin/table-pointer-lists on revision 1: the brief, the trial
units and the cases all changed.

**Proof.** Every expected value was derived twice and the two agree on all 46 cases: by a codec
written for this card from SPEC-TABLES at BASE (§3, §3.1, §4, §6.5, §16.7, §16.14, §22), and by
a reference implementation of the card run on the same requests. Through the scorer: BASE is
fail (gate fail, referee red); a reference implementation is pass; the hard-coded codec described
above (Album and Photo written in, the IR used only to claim tables) passes the gate and the six
shared cases and is fail on the added `gallery` cases. Receipts:
`perfection/receipts/kotlin/table-pointer-lists/`.
