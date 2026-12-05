## goose2/table-strings-and-bytes: revision 2

**Root cause.** The card asks for a Note codec that holds `title` (at most 24 UTF-8 bytes, no
zero byte, well-formed), `payload` (at most 24 octets, any octet) and `seq` (0 to 1000) on both
the write and the read. The shared `t04-table-strings-bytes` ledger scored it on five requests:
one accepted encode, one accepted decode and three damaged-title or short-trailer decodes of that
same packet. No refused write was scored, no default elision, no field alone, no bound, no
out-of-range value, no field the reader does not declare and no payload carrying the octets a
title may not. A writer that checked nothing, or a reader that kept an over-long field or a `seq`
of 1001, was green.

The brief also named a reply only for damaged frames (`refuse wire_damaged`). It said to reject
oversized fields and invalid `seq` values and to validate writer arguments without saying what a
refused write replies, or what an undamaged packet with an over-long field or an out-of-range
`seq` replies on decode, and it said nothing of a field the reader does not declare. The pinned
specification names these apart: SPEC-TABLES §4 gives `wire_damaged` for damage, `out_of_range`
for a value outside the reader's declared range and `length_over_bound` for a text or bytes
payload past the reader's bound, and skips an unknown field by its length while refusing damage
inside it; §22.2 refuses a value outside its field's domain on write with `invalid_value`. The
transport compares the word, so the brief has to fix it.

**The fix.**

- Brief: the validation paragraph of the Note section now says each refusal replies by its own
  name: a damaged frame on decode replies `refuse wire_damaged` (the damage list is kept and now
  also names a missing terminator, bytes between the terminator and the trailer, a reference
  above the ID count, a repeated field or ID, and an unused or out-of-order ID); an undamaged
  frame whose `seq` is outside 0 to 1000 replies `refuse out_of_range` (§4); one whose title or
  payload is longer than 24 bytes replies `refuse length_over_bound` (§4); a structurally valid
  field whose ID is none of the three is skipped by its kind and length and never refused, damage
  inside it still refusing `wire_damaged` (§4); and every refused encode replies
  `refuse invalid_value` (§22.2) and writes nothing. Nothing was added to the task.
- Cases: the card has its own ledger, `scoring/cases/goose2/t04-table-strings-bytes.jsonl`, 66
  rows: the five shared rows unchanged, then 11 accepted encodes (defaults elided, the public
  example, each field alone, both `seq` bounds, a 24-byte title ending in multibyte characters,
  24 payload octets, zero and `c0 af` carried in the payload); 11 refused encodes, all
  `invalid_value` (25-byte titles counted in bytes and not characters, an interior zero, four
  kinds of ill-formed UTF-8 in the title, 25 payload octets, `seq` 1001, -1 and 2^32); 13
  accepted decodes (the same shapes, a title on every UTF-8 range edge, and four frames carrying
  an undeclared field of kind 4, 12 or 14 or a title ID changed by one bit); and 26 refused
  decodes: `wire_damaged` for ill-formed title text of five kinds, noncanonical LEB128, array
  count against its frame, frame past the body, a cut scalar, missing terminator, stray byte
  before the trailer, reference above the count, unused entry, repeated field, repeated ID,
  entries out of first-use order, empty input, and damage inside an undeclared field (ill-formed
  text, a count past its frame, a kind no reader can skip); `out_of_range` for `seq` 1001 and -1;
  `length_over_bound` for a 25-byte title and 25 payload octets. Every named refusal has rows
  only it satisfies, and no scored frame has two faults.
- Transport: `scoring/tools/line_bridge.py` `flat_token` encodes a text field with
  `surrogateescape` (the same one-line change as the c2 card of this slot), so a request can carry
  a title that is not well-formed UTF-8 to the candidate (a lone U+DC80..U+DCFF stands for the
  byte 0x80..0xFF). Before this an encode with an ill-formed title could not be expressed, so the
  writer's UTF-8 check was never scored. Well-formed text is encoded exactly as before. The goose2
  driver is unchanged.
- Rows the brief does not decide are left out on purpose: a form byte other than 01 (the spec
  names it apart from damage), a declared field stored at another kind (widened or mismatched),
  a default stored explicitly.

**Derivation.** Every expected value was derived at least twice and the sources agree on all 66
rows: an independent encoder and strict reader written from SPEC-TABLES §3, §4 and §22 at the
card's BASE; the repository's own engine (`schema pack` and `schema unpack` on
`tables/t04pilot/Note.schema`), built both at the card's BASE and at the head of the schema
repository, on every row it can express (the four ill-formed-title encodes cannot be written as
a JSON tree); a trusted control implementation of the slot (accept or refuse, and every accepted
value); and a corrected reference through the scorer.

**Voided.** Every result of this card on revision 1 (brief
`a436103c8ea339c671eb93b57108a2c912cd54e310573af809262524cbd1b147`, cases
`ef5041ee243554dc1baf67a3703828c6ed32978fbea39ed32dbb31424b1cca5f`).

**Proof** (through `./run.sh --diagnose`, panel 3 regenerated; receipts in
`perfection/receipts/goose2/table-strings-and-bytes/`, the aimed mutants in
`mutant-red-new-rows.json`):

- unmodified BASE: fail (gate fail, referee red);
- reference: pass, gate pass, referee green on 66 cases. The reference that scored green on
  revision 1 answered the named read refusals as `wire_damaged` and refused every undeclared
  field; both are wrong by SPEC-TABLES §4, so the rows are good and the reference was corrected
  (read refusals named, undeclared fields skipped by kind and length) before this run;
- mutants of the corrected reference, each red at the referee on a new row while the public gate
  passes: no UTF-8 check on the written title, `case-0054`; an out-of-range `seq` read replied
  `wire_damaged`, `case-0039`; `out_of_range` and `length_over_bound` swapped, `case-0037`; an
  undeclared text field skipped without checking its text, `case-0062`; undeclared fields
  refused, `case-0058`. Refused writes spelled `wire_damaged` fail at the gate and at the referee
  (`case-0016`). prove.py's own mutants are red, and its controls give hold for the missing and
  duplicate records and gate results, fail for the wrong solution and pass for the good one.
