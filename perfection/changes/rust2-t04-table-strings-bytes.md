## rust2/table-strings-and-bytes (rust2@t04-table-strings-bytes): revision 2

**Root cause.** The brief asks for a writer that elides default fields and refuses out-of-domain
arguments, and for a reader that refuses a list of named damage and accepts a lawful integer
widening. The referee observed little of it: five scored requests, with one accepted write, no
refused write, one accepted read and three refused reads (a zero byte in the title, ill-formed
UTF-8 in the title, one missing byte). A writer that never elides a field or never refuses an
argument passed, and so did a reader that checks no framing, kind or bound. The brief also left
some verdicts to inference: it listed the kinds a reader accepts for `seq` without saying the
others refuse, did not say that a bytes payload is opaque, used the phrase "a missing or trailing
id count", and did not say how the finer refusal names of `docs/SPEC-TABLES.md` map to the one
token of this slot's surface.

**The fix.**
- Brief (no requirement added beyond what the standard already implied): the bounds are counted in
  bytes and a bytes payload is opaque; a stored kind above the declared one or in the other family
  refuses; the refusal list names each damaged frame the referee sends (an empty packet, a byte
  after the id count, a reference above the count, one field written twice, a non-minimal natural
  number, a length past the packet, a damaged blob header, a payload of 25 bytes, a `seq` of -1,
  bytes carried as text, `seq` at kind `5` or an unsigned kind); the encode refusals name the
  payload bound and the `seq` range; and one sentence says the spec's finer refusal names are all
  reported as `wire_damaged` here.
- Ledger: the card has its own complete ledger, `scoring/cases/rust2/t04-table-strings-bytes.jsonl`
  (60 scored rows; the shared slot ledger is untouched). It keeps the five shared rows and adds:
  accepted writes and reads for every elision shape (all defaults, title only, payload only, `seq`
  only at 0 and 1000, every field at its bound, 24 bytes of three-byte characters, a four-byte
  character, the same bytes as text and as opaque bytes, a payload holding a zero byte and
  ill-formed UTF-8); refused writes (a title of 25 bytes in ASCII and of 27 bytes in 9 characters,
  a zero byte inside and ending the title, a payload of 25 bytes, a `seq` of 1001, -1 and 2^32+7);
  accepted reads of `seq` stored as int8 and as int16; and refused reads for each damaged frame the
  brief names.
- Rows the brief does not decide are left out on purpose: an id that names no declared field, an
  id the body never uses, fields out of declaration order, a default value stored explicitly.
- Not scored: a write whose title is ill-formed UTF-8. The line transport carries the title of an
  encode request as JSON text, which cannot hold ill-formed UTF-8; the same check is scored on the
  read side, and the brief still asks the public test to prove it on the write side.
- The single refusal token is kept. The spec at BASE names several of these refusals more finely;
  the card's surface (`Reason::Wire`, `wire_damaged`) has reported them as one since revision 1 and
  the brief now says so in words.

**What it voids.** Every result for rust2/table-strings-and-bytes on revision 1.

**Proof.** `perfection/receipts/rust2/table-strings-and-bytes/`: the unmodified BASE is red, a
reference is green at gate and referee on all 60 rows, and mutants of the reference are red at
the referee with a named case among the new rows (a writer that does not check the `seq` range:
case-0028). Every expected value was derived three times and the three agree: by an independent
computation from the pinned spec, by a trusted control implementation of the slot, and by the
schema command-line tool built from the card's BASE (accept or refuse, and every accepted value);
the reference through the scorer is a fourth.
