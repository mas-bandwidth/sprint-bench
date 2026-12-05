## c2/table-strings-and-bytes (c2@t04-table-strings-bytes): revision 2

**Root cause.** The brief asks for a writer that elides default fields and validates its
arguments (title length in bytes, interior zero, UTF-8; payload length; seq range) and for a
reader that refuses a list of named damage, while payload carries any octet. The referee
observed little of that: five scored requests, one accepted write and no refused write, one
accepted read, and three refused reads of the same packet. A writer that checks nothing, a
writer that never elides a field, or a reader that checks no framing passed. The brief also
named a reply only for a damaged frame: the reply for a refused write, and for an undamaged
frame holding an over-long field or an out-of-range seq, was left open, and nothing said what
a reader does with a field it does not declare.

**The fix.**
- Brief (one run of sentences in the validation paragraph): every refusal is `refuse NAME`,
  named as the spec names it. Decode: `wire_damaged` for a damaged frame (unchanged list);
  on an undamaged frame, `out_of_range` for a seq outside 0 to 1000 and `length_over_bound`
  for a title or payload over 24 bytes (SPEC-TABLES §4). Encode: `invalid_value` for any
  argument outside the declaration (§22.2). A field whose ID is none of the three is skipped
  by its kind and length and never refused, damage inside it still refusing (§4).
- Ledger: the card has its own complete ledger, `scoring/cases/c2/t04-table-strings-bytes.jsonl`
  (56 scored rows; the shared slot ledger is untouched). It keeps the five shared rows and adds:
  accepted writes for the elision shapes (title only, payload only, seq only, pairs, all three
  at their bounds, 2, 3 and 4 byte UTF-8, a payload holding zero, an overlong sequence, `ff fe`
  and a surrogate); ten refused writes (a title of 25 bytes in ASCII and in multi-byte text,
  an interior zero, three kinds of ill-formed UTF-8, a payload of 25 octets, a seq of 1001,
  -1 and 2^32+7); accepted reads (defaults, bounds, partial records, opaque payload octets,
  and four frames carrying an undeclared field of kind 8, 12 or 14 or a title ID changed by
  one bit); and refused reads: truncation, an empty image, a missing, trailing or wrong ID
  count, a reference above the count, a missing terminator, a duplicate ID, a field written
  twice, non-minimal LEB128 in a reference, a text length and an array count, a length past
  the body, a cut scalar, a kind no reader can skip, four kinds of ill-formed text, a wrong
  element kind and a short array frame (`wire_damaged`); a seq of 1001 and of -1
  (`out_of_range`); a title and a payload of 25 bytes (`length_over_bound`). No scored frame
  has two faults.
- Transport: `scoring/tools/line_bridge.py` `flat_token` encodes a text field with
  `surrogateescape`, so a request can carry a title that is not well-formed UTF-8 to the
  candidate (a lone U+DC80..U+DCFF stands for the byte 0x80..0xFF). Before this an encode
  request with ill-formed text could not be expressed, so the writer's UTF-8 check was never
  scored. Well-formed text is encoded exactly as before. The c2 driver is unchanged: it prints
  the candidate's own reply, so each refusal name reaches the judge as the candidate wrote it.
- Rows the brief does not decide are left out on purpose: a form byte other than 01 (the spec
  names it apart from damage), a declared field stored at another kind (widened or
  mismatched), an ID the body never uses, fields out of first-use order, a default stored
  explicitly.

**What it voids.** Every result for c2/table-strings-and-bytes on revision 1.

**Proof.** `perfection/receipts/c2/table-strings-and-bytes/`: the unmodified BASE is red; a
reference (corrected for the named read refusals) is green at gate and referee on all 56 rows;
mutants of the reference are red at the referee with a named case among the new rows while
green on the five shared rows (`mutants-new-rows.json`). Every expected value was derived
twice or more: by an independent computation from the pinned spec, by a trusted control
implementation of the slot (accept or refuse, and every accepted value), and by the reference
through the scorer.
