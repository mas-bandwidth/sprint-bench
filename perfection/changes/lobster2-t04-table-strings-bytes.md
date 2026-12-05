## lobster2/table-strings-and-bytes (lobster2@t04-table-strings-bytes): revision 3

**Root cause.** The brief asks for a writer that elides default fields and refuses out-of-domain
arguments, and for a reader that refuses a list of named damage (form byte, id count, duplicate
ids, kinds, bounds, UTF-8, non-minimal natural numbers) and accepts a lawful integer widening.
The referee observed little of that: five scored requests, one accepted write and no refused
write, one accepted read, and three refused reads (an interior zero, two ill-formed bytes, one
missing byte). A writer that never elides a field, never refuses an argument, or a reader that
checks none of the framing, kinds or bounds, passed. The brief also stated the value domain only
for the reader, leaving the writer's refusal of a `seq` outside its range to inference, and it gave
a refused write, a value outside its range and a damaged frame one shared name.

**Revision 2 to 3.** Revision 2 still gave every refusal one status and the name `wire_damaged`:
a write of an out-of-domain argument came back as frame damage, a read of an out-of-range `seq` or
an over-long title was indistinguishable from damage, and its negative control let a reader refuse
a structurally valid unknown field. Revision 3 names the refusals apart, makes the unknown field a
skip, carries ill-formed text to the writer, checks the decode bit count, and has the driver end a
malformed token line with a nonzero exit instead of answering a refusal itself. Everything below
describes revision 3.

**The fix.**
- Brief: the refusals are named apart, as the spec names them. A write of an argument outside the
  declaration is `invalid_value` (SPEC-TABLES §22.2), status `1` of `t04_encode`. A read has three:
  `wire_damaged` (status `1`) for a damaged frame, `out_of_range` (status `2`) for an undamaged
  frame whose `seq` is outside `0..1000`, and `length_over_bound` (status `3`) for an undamaged
  frame whose title or payload is over 24 bytes (§4). Revision 1 gave all of these one status and
  one name. One sentence says the writer refuses the same out-of-domain values the reader does,
  and one says a frame with more than one fault may report any of them (no scored frame has two).
  An entry whose id is no declared field's is an unknown field and is skipped (§4); revision 1 let a
  reader refuse it, and its negative control accepted either outcome. The decode result's bit count
  is defined (eight times the packet's byte count). The transport sentence no longer cites a file
  outside the BASE tree.
- Driver (`scoring/lobster2/driver_t04.lobster`): prints the name of the status returned
  (`invalid_value` on encode; `wire_damaged`, `out_of_range`, `length_over_bound` on decode); a
  status outside the contract ends the case with a nonzero exit, and so does an accepted read whose
  bit count is not eight times the packet's byte count (the reply line carries no bit count).
- Transport (`scoring/tools/line_bridge.py`, one line): a text field of an encode request may hold
  lone low surrogates U+DC80..U+DCFF, each standing for the one byte 0x80..0xFF, so a write whose
  title is ill-formed UTF-8 reaches the candidate. Requests without them are carried as before.
- Ledger: the card has its own complete ledger, `scoring/cases/lobster2/t04-table-strings-bytes.jsonl`
  (66 scored rows; the shared slot ledger is untouched). It keeps the five shared rows and adds:
  accepted writes for every elision shape (all defaults, title only, payload only, `seq` only,
  pairs, all three at their bounds, 2, 3 and 4 byte UTF-8); refused writes (title of 25 bytes in
  ASCII and in multi-byte text, interior zero, ill-formed UTF-8 of three sorts, payload of 25 bytes,
  `seq` of 1001, -1 and 2^32+7);
  accepted reads (defaults, bounds, partial records, `seq` stored as int8 and as int16, and six
  frames with an unknown field of each carried kind that must be skipped); and refused
  reads for each kind of damage the brief names: truncation, an empty packet, a wrong form byte, a
  missing, trailing or wrong id count, a reference above the count, a missing terminator, a
  duplicate id, a field written twice, non-minimal natural numbers, a length past the body, an
  unknown kind, text and bytes at the wrong kind, `seq` at a wider or unsigned kind, values outside
  their bounds, ill-formed UTF-8 of five sorts, and a damaged blob header.
- Each refusal name has rows only it satisfies: 10 `invalid_value`, 2 `out_of_range`,
  2 `length_over_bound`, 29 `wire_damaged`.
- Rows the brief does not decide are left out on purpose: an
  id the body never uses, fields out of declaration order, a default value stored explicitly.

**What it voids.** Every result for lobster2/table-strings-and-bytes on revisions 1 and 2.

**Proof.** `perfection/receipts/lobster2/table-strings-and-bytes/`: the unmodified BASE is red, a
reference (corrected for the named statuses) is green at gate and referee on all 66 rows, and mutants of the reference are red at
the referee with a named case among the new rows. Every expected value was derived twice or more:
by an independent computation from the pinned spec, by a trusted control implementation of the
slot (accept or refuse, and every accepted value), and by the reference through the scorer.
