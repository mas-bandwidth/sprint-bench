## lobster2/table-strings-and-bytes (lobster2@t04-table-strings-bytes): revision 2

**Root cause.** The brief asks for a writer that elides default fields and refuses out-of-domain
arguments, and for a reader that refuses a list of named damage (form byte, id count, duplicate
ids, kinds, bounds, UTF-8, non-minimal natural numbers) and accepts a lawful integer widening.
The referee observed little of that: five scored requests, one accepted write and no refused
write, one accepted read, and three refused reads (an interior zero, two ill-formed bytes, one
missing byte). A writer that never elides a field, never refuses an argument, or a reader that
checks none of the framing, kinds or bounds, passed. The brief also stated the value domain only
for the reader, leaving the writer's refusal of a `seq` outside its range to inference, and it gave
a refused write, a value outside its range and a damaged frame one shared name.

**The fix.**
- Brief: the refusals are named apart, as the spec names them. A write of an argument outside the
  declaration is `invalid_value` (SPEC-TABLES §22.2), status `1` of `t04_encode`. A read has three:
  `wire_damaged` (status `1`) for a damaged frame, `out_of_range` (status `2`) for an undamaged
  frame whose `seq` is outside `0..1000`, and `length_over_bound` (status `3`) for an undamaged
  frame whose title or payload is over 24 bytes (§4). Revision 1 gave all of these one status and
  one name. One sentence says the writer refuses the same out-of-domain values the reader does,
  and one says a frame with more than one fault may report any of them (no scored frame has two).
- Driver (`scoring/lobster2/driver_t04.lobster`): prints the name of the status returned
  (`invalid_value` on encode; `wire_damaged`, `out_of_range`, `length_over_bound` on decode); a
  status outside the contract ends the case with a nonzero exit.
- Ledger: the card has its own complete ledger, `scoring/cases/lobster2/t04-table-strings-bytes.jsonl`
  (57 scored rows; the shared slot ledger is untouched). It keeps the five shared rows and adds:
  accepted writes for every elision shape (all defaults, title only, payload only, `seq` only,
  pairs, all three at their bounds, 2, 3 and 4 byte UTF-8); refused writes (title of 25 bytes in
  ASCII and in multi-byte text, interior zero, payload of 25 bytes, `seq` of 1001, -1 and 2^32+7);
  accepted reads (defaults, bounds, partial records, `seq` stored as int8 and as int16); and refused
  reads for each kind of damage the brief names: truncation, an empty packet, a wrong form byte, a
  missing, trailing or wrong id count, a reference above the count, a missing terminator, a
  duplicate id, a field written twice, non-minimal natural numbers, a length past the body, an
  unknown kind, text and bytes at the wrong kind, `seq` at a wider or unsigned kind, values outside
  their bounds, ill-formed UTF-8 of five sorts, and a damaged blob header.
- Rows the brief does not decide are left out on purpose: an id that names no declared field, an
  id the body never uses, fields out of declaration order, a default value stored explicitly.
- Not scored: a write whose title is ill-formed UTF-8. The line transport carries the title of an
  encode request as JSON text, which cannot hold ill-formed UTF-8; the same check is scored on the
  read side.

**What it voids.** Every result for lobster2/table-strings-and-bytes on revision 1.

**Proof.** `perfection/receipts/lobster2/table-strings-and-bytes/`: the unmodified BASE is red, a
reference (corrected for the named statuses) is green at gate and referee on all 57 rows, and mutants of the reference are red at
the referee with a named case among the new rows. Every expected value was derived twice or more:
by an independent computation from the pinned spec, by a trusted control implementation of the
slot (accept or refuse, and every accepted value), and by the reference through the scorer.
