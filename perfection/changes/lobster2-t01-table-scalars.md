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

## lobster2/table-scalars (lobster2@t01-table-scalars): revision 3

**Root cause.** Revision 2 named one refusal, `wire_damaged`, for every damaged frame and every
out-of-domain write, so the brief and the referee could not tell a write refusal from a read
refusal: `docs/SPEC-TABLES.md` refuses an argument outside its field's range on write
`invalid_value` (§22.2) and a landed value outside the reader's range `out_of_range` (§4), and
names a kind that is not a lawful widening `kind_mismatch` (§4) and a form byte other than `1`
`newer_form`, or `message_form_as_file` for form `2` (§3). A solution that swapped any two of them
passed. The brief also let a reader refuse an entry whose id names no declared field, which §4
reads as an unknown field and skips; its negative control accepted that refusal. Its trial
contract cited a file the solver cannot see.

**The fix.**
- Brief: the reader's rules are listed one by one, each with its own refusal name: the first
  byte (`message_form_as_file` for `2`, `newer_form` for any other byte but `1`, an empty packet
  `wire_damaged`), the lawful widening and `kind_mismatch` for any other kind in `2..9`,
  `out_of_range` for a landed value outside `min..max`, an unknown field skipped at its kind's
  width and held to every damage rule, and the damage list (`wire_damaged`, now also naming a
  kind byte outside `2..9` and a value that runs past the body). The writer refuses an argument
  outside its range `invalid_value`. The trial contract gives each refusal its own status code
  (`1` `wire_damaged`, `2` `kind_mismatch`, `3` `out_of_range`, `4` `invalid_value`, `5`
  `newer_form`, `6` `message_form_as_file`) and the reply `refuse <name>`. The gate test asserts
  each refusal by name and reads one extra unknown entry; the negative control now requires the
  mutated id to be skipped (the field back at its default), not refused. The trial contract's
  token line is described without naming a file outside the solver's tree.
- Driver (`scoring/lobster2/driver_t01.lobster`): prints the refusal named by the status code;
  an unknown status code or a request token it cannot parse is a failed case, never a refusal
  on the candidate's behalf.
- Ledger (`scoring/cases/lobster2/t01-table-scalars.jsonl`, 69 scored rows): every refusal row
  expects its own name; added two write refusals, four unknown-field reads that land (after,
  alone, between two declared fields, an int64 outside every declared range), three unknown-field
  refusals (kind 37, a value past the body, its id twice), form bytes `2` and `3` alone and `0`
  over a valid body, three more read range refusals and four more kind mismatches (above the
  declared kind, and the other family both ways). The count-below-the-ids row now refuses
  `wire_damaged` whatever order a reader checks in.

**What it voids.** Every result for lobster2/table-scalars on revisions 1 and 2.

**Proof.** `perfection/receipts/lobster2/table-scalars/`: the unmodified BASE is red; a reference
corrected to this revision is green at gate and referee on all 69 rows; the revision-2 reference
is red (it answers every refusal `wire_damaged` and refuses unknown fields); mutants that swap
`invalid_value` and `out_of_range`, refuse an unknown field, collapse `kind_mismatch` or collapse
the two form refusals are each red with a named case among the new or changed rows. Every
expected value was derived twice: by an independent computation from the pinned spec and by the
schema command built from the BASE tree (`pack`/`unpack`, every row, refusal names included).
