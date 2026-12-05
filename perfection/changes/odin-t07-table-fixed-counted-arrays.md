## odin/table-fixed-and-counted-arrays: revision 2

**Root cause.**

- The trial scored two units, `tables/t07pilot/Basket.schema` and `tables/stream/Stream.schema`
  (root `Feed`). `Feed` holds a union with a table arm, arrays of pointers and shared nodes, so
  most of the shared cases needed unions, pointers and the node table, which are other slots'
  work. The shared ledger held few cases on Basket.
- The brief asked for an "IR-driven emission helper" called from the slot test, without saying
  what it is called or what it returns. The hook returns only an error, so no emitted output
  could be observed, and the referee compiled only the runtime file.
- The brief listed `count_over_bound` and `wire_damaged` without saying which input takes which,
  and said nothing about refusals on encode, where SPEC-TABLES §22.2 names `invalid_value`.
- The tail rule ("tail past used count keeps prior storage") did not match §3: a read starts from a
  fresh table, so a short fixed array keeps its tail at the defaults.

**The fix.**

- Brief: the scope is the Basket unit in the variable (Form-1) form. The read rules are stated: a
  fresh table, a short fixed array's tail at its defaults, absent fields at their birth values, an
  unknown field skipped by its length (§4). There is one public vector. The refusals are assigned:
  on decode, `count_over_bound` for a wire count outside the declared shape and `wire_damaged` for
  damaged framing; on encode, `invalid_value` for a value outside the field's domain (§22.2).
- Emitter: the brief names `func EmitT07Arrays(u *ir.Unit) (string, error)`. It returns one Odin
  source file of package `t07arrays` declaring the type `Array_Shape` and the variable
  `array_shapes`, one element per fixed or counted array field. The hook returns its error.
- Driver (`scoring/odin/t07/`, entry in `scoring/tools/trial_native.py`): the trial still builds
  the runtime slot as before. It also compiles a small Go program inside the submitted checkout
  that loads a unit with the checkout's compiler and prints what `EmitT07Arrays` returns. It runs
  that program on `tables/t07pilot` and on a second unit of its own (`Depot.schema`: two tables,
  other array shapes, scalar fields between them). It compiles each output with Odin as its own
  package, beside a small reader built once per unit, and answers `describe` requests from
  `array_shapes`. Requests of every other op go to the runtime slot unchanged.
  `scoring/test_trial_native.py` holds the recipe.
- Ledger: the card has its own ledger of 51 cases, kept with the private referee and pinned by the
  card's `cases_sha256` (it replaces the shared slot ledger for this card; the shared one is
  unchanged):
  - eight values decoded and encoded (each count bound, integer extremes, the birth state, each
    field riding alone, a label of 0 against its default of 1);
  - five lawful files no canonical writer produces (fields stored at birth values, a short fixed
    array, another field order, an unknown scalar field and an unknown array field, both skipped);
  - four count refusals and nine damage refusals on decode;
  - one encode that pads a short fixed array, and six encode refusals (`invalid_value`);
  - ten emitter observations over the two units.

**What it voids.** Every result for odin/table-fixed-and-counted-arrays on revision 1: the brief,
the trial and the cases all changed.

**Proof.** Every expected value was derived twice, and the two agree on every case: a codec written
from SPEC-TABLES at BASE, and the format's reference implementation at the head of the schema
repository; for the emitter rows, the checker's IR for each unit. Through the scorer: BASE is fail
(gate fail, referee red); a reference implementation is pass. An emitter that declares no element
is fail at case-0041, one that writes 0 for a counted array's minimum is fail at case-0041, and a
runtime that refuses unknown fields is fail at case-0019; all three pass the public gate. The receipts are
kept with the private referee.

## odin/table-fixed-and-counted-arrays: revision 3

**Root cause.** The revision-2 case ledger was published by mistake, so its cases no longer test
anything a solver could not have read.

**The fix.** A fresh ledger of 59 cases, kept with the private referee and pinned by the card's
`cases_sha256`. It covers the same classes as before with new values, new files and a new order
(values decoded and encoded at each count bound, lawful files no canonical writer produces,
every decode refusal and every encode refusal the brief names), and shares no request with the
revision-2 ledger or with any other ledger of this slot.
The referee's second unit (`Depot.schema`) is replaced by a new one: three tables of integer
scalars and of fixed and counted arrays, other shapes than before. The brief is unchanged.

**What it voids.** Every result for odin/table-fixed-and-counted-arrays on revision 2.

**Proof.** Every expected value was derived twice and the two agree: two codecs written from
SPEC-TABLES at BASE, and the format's reference implementation at the head of the schema
repository; for the emitter rows, the checker's IR of the new unit. Through the scorer:
BASE is fail; a reference implementation is pass on every case; the earlier hand mutants are
fail with a named case. The receipts are kept with the private referee.
