## rust2/table-strings-and-bytes (rust2@t04-table-strings-bytes): revision 2

**Root cause.** The brief asks for a writer that elides default fields and refuses out-of-domain
arguments, and for a reader that refuses damage, refuses a narrowed kind, an out-of-range value
and an over-long field, and accepts a lawful integer widening. The referee observed little of
it: five scored requests, with one accepted write, no refused write, one accepted read and three
refused reads (a zero byte in the title, ill-formed UTF-8 in the title, one missing byte). A
writer that never elides a field or never refuses an argument passed, and so did a reader that
checks no framing, kind or bound. The surface also had one refusal for everything
(`Reason::Wire`, `wire_damaged`), where `docs/SPEC-TABLES.md` at BASE names a refused read by
its cause (§4: `wire_damaged`, `kind_mismatch`, `out_of_range`, `length_over_bound`) and a
refused write `invalid_value` (§22.2); a solution that swapped those causes could not be told
apart. The brief listed a wrong form byte as damage, which the spec names otherwise, and said
nothing of a field whose id the reader does not declare, which §4 skips.

**The fix.**
- Surface and brief: `Reason` has five variants, one per refusal name (`Wire`, `KindMismatch`,
  `OutOfRange`, `LengthOverBound`, `InvalidValue`). The refusal list is grouped by name: damage
  (framing, ill-formed stored text, a kind no reader can skip) is `wire_damaged`; text carried as
  bytes, bytes as text and `seq` at kind `5` or an unsigned kind are `kind_mismatch`; a stored
  `seq` outside 0..1000 is `out_of_range`; a stored title or payload of 25 bytes is
  `length_over_bound`; every refused encode argument is `invalid_value`. A field whose id is none
  of the three is skipped by its kind and length and never refused, damage inside it still
  refusing, and the negative control now requires that skip. The wrong form byte is dropped from
  the list (no case sends one). The bounds are counted in bytes, a bytes payload is opaque, and a
  kind above the declared one or in the other family refuses. The driver contract describes the
  token line without naming a file the solver cannot see.
- Driver: `scoring/rust2/driver_t04.rs` maps each variant to its name; an encode request whose
  tokens do not parse answers `refuse invalid_value`.
- Transport: `scoring/tools/line_bridge.py` `flat_token` encodes text with `surrogateescape`, so a
  request can carry a title that is not well-formed UTF-8 to the candidate (a lone
  U+DC80..U+DCFF stands for the byte 0x80..0xFF); well-formed text is encoded exactly as before.
  This is the same change the c2 card of this slot makes.
- Ledger: the card has its own complete ledger, `scoring/cases/rust2/t04-table-strings-bytes.jsonl`
  (67 scored rows; the shared slot ledger is untouched). It keeps the five shared rows and adds:
  accepted writes and reads for every elision shape (all defaults, title only, payload only, `seq`
  only at 0 and 1000, every field at its bound, 24 bytes of three-byte characters, a four-byte
  character, the same bytes as text and as opaque bytes, a payload holding a zero byte and
  ill-formed UTF-8); eleven refused writes (a title of 25 bytes in ASCII and of 27 bytes in 9
  characters, a zero byte inside and ending the title, three kinds of ill-formed UTF-8 in the
  title, a payload of 25 bytes, a `seq` of 1001, -1 and 2^32+7), all `invalid_value`; accepted
  reads of `seq` stored as int8 and int16; four accepted reads that skip an unknown field (kind 8,
  12 or 14, and a title id changed by one bit); and refused reads under each name: framing damage
  and ill-formed text (also inside an unknown field) as `wire_damaged`, four `kind_mismatch`
  rows, three `out_of_range` rows (one a `-1` stored as int8), two `length_over_bound` rows. No
  scored frame has two faults.
- Rows the brief does not decide are left out on purpose: a form byte other than `1`, an id the
  body never uses, fields out of first-use order, a default value stored explicitly.

**What it voids.** Every result for rust2/table-strings-and-bytes on revision 1.

**Proof.** `perfection/receipts/rust2/table-strings-and-bytes/`: the unmodified BASE is red; a
reference (corrected for the named refusals and the unknown-field skip) is green at gate and
referee on all 67 rows; mutants of the reference are red at the referee on the new rows, each on
exactly the rows of its fault, while the five shared rows stay green (`mutants-new-rows.json`):
refused writes named `wire_damaged` (case-0023..0033), `out_of_range` and `length_over_bound`
swapped (case-0046..0048), a kind mismatch named `wire_damaged` (case-0055..0058), an unknown
field refused (case-0059..0062), and a writer that checks only the zero byte of the title
(case-0028..0030). Every expected value was derived three times and the three agree: by an
independent computation from the pinned spec, by a trusted control implementation of the slot
(accept or refuse, and every accepted value), and by the schema command-line tool built from the
card's BASE, whose read refusal names match every named read row; the reference through the
scorer is a fourth.
