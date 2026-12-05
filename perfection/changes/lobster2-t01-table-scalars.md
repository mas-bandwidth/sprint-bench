## lobster2/table-scalars (lobster2@t01-table-scalars): revision 2

**Root cause.** The brief asks for a writer that elides each field at its declared default and
refuses out-of-domain arguments, and for a reader that resolves fields through the id table,
applies defaults, accepts a lawful integer widening and refuses a list of named damage. The
referee observed almost none of it: three scored requests, one accepted write, one accepted read
(the same record) and one refused read (that packet with its last byte removed). A writer that
never elides a field or never refuses an argument, and a reader that reads fields by position,
ignores kinds and ranges or checks no framing, passed. The brief also left some of the damage its
reader must refuse to inference from the cited specification.

**The fix.**
- Brief: one sentence in the wire paragraph names the remaining damage a reader refuses (a
  non-minimal natural number, a reference above the id count, one id twice in the id table, one
  reference used by two entries, a stored kind above the declared one, a body without its
  terminator, an id count that does not account for the bytes after the terminator). Each is the
  rule of `docs/SPEC-TABLES.md` §3 and §4 at the pinned BASE. No other requirement changed.
- Ledger: the card has its own complete ledger, `scoring/cases/lobster2/t01-table-scalars.jsonl`
  (50 scored rows; the shared slot ledger is untouched). It keeps the three shared rows and adds:
  accepted writes (all defaults, each field alone including a zero that is not the default, both
  sets of range bounds, a pair, values one off each default); refused writes (each field outside
  its range, including a `delta` that still fits its storage width); accepted reads (defaults,
  each field alone, both sets of bounds, a partial record, every field stored one kind narrower,
  two fields stored as int8); and refused reads: an empty packet, truncation, form bytes 0 and 2,
  a missing id count, a byte after it, a count above and below the ids present, one id twice in
  the table, one reference used twice, a reference above the count, each field's stored value
  outside its range, an unknown kind, a kind of the other integer family in both directions, a
  kind wider than declared, a non-minimal reference and terminator, and a missing terminator.
- Rows the brief does not decide are left out on purpose: an id that names no declared field, an
  id the body never uses, fields out of declaration order, a default value stored explicitly.

**What it voids.** Every result for lobster2/table-scalars on revision 1.

**Proof.** `perfection/receipts/lobster2/table-scalars/`: the unmodified BASE is red, a reference
is green at gate and referee on all 50 rows, and mutants of the reference are red at the referee
with a named case among the new rows. Every expected value was derived twice or more: by an
independent computation from the pinned spec, by a trusted control implementation of the slot,
and by the reference through the scorer.
