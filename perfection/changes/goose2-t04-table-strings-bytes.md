## goose2/table-strings-and-bytes: revision 2

**Root cause.** The card asks for a Note codec that holds `title` (at most 24 UTF-8 bytes, no
zero byte, well-formed), `payload` (at most 24 octets, any octet) and `seq` (0 to 1000) on both
the write and the read. The shared `t04-table-strings-bytes` ledger scored it on five requests:
one accepted encode, one accepted decode and three damaged-title or short-trailer decodes of that
same packet. No refused write was scored at all, no default elision, no field alone, no bound, no
out-of-range value and no payload carrying the octets a title may not. A writer that checked
nothing, or a reader that kept an over-long field or a `seq` of 1001, was green.

The brief also named a reply only for damaged frames (`refuse wire_damaged`). It said to reject
oversized fields and invalid `seq` values and to validate writer arguments, without saying what a
refused write replies, or what a well-framed packet with an over-long field or an out-of-range
`seq` replies on decode. The pinned specification gives several diagnostic names for these
(SPEC-TABLES §4, §22.2) and says the verdict, not the name, is the contract; the transport here
compares the word, so the brief has to fix it.

**The fix.**

- Brief: one run of sentences in the Note section now states that the transport has one refusal
  reply for each direction: every decode that yields no value replies `refuse wire_damaged` (the
  damage list is unchanged and now also names a missing terminator, bytes between the terminator
  and the trailer, a reference above the ID count, a repeated field or ID, an unused or
  out-of-order ID, an over-long title or payload and an out-of-range `seq`), and every refused
  encode replies `refuse invalid_value` (§22.2) and writes nothing. Nothing else in the body
  changed, and nothing was added to the task.
- Cases: the card has its own ledger, `scoring/cases/goose2/t04-table-strings-bytes.jsonl`, 54
  rows: the five shared rows unchanged, then 11 accepted encodes (defaults elided, the public
  example, each field alone, both `seq` bounds, a 24-byte title ending in multibyte characters,
  24 payload octets, zero and `c0 af` carried in the payload), 7 refused encodes (25-byte titles
  counted in bytes and not characters, an interior zero, 25 payload octets, `seq` 1001, -1 and
  2^32), 9 accepted decodes (the same shapes, plus a title on every UTF-8 range edge) and 22
  refused decodes (ill-formed title text of five kinds, over-long title and payload, `seq` 1001
  and -1, noncanonical LEB128, array count against its frame, frame past the body, missing
  terminator, stray byte before the trailer, reference above the count, unused entry, repeated
  field, repeated ID, entries out of first-use order, empty input).
- The shared ledger, the driver and the scorer are unchanged.

**Limit, stated.** The line transport builds the `title` token from a JSON string, so a title of
ill-formed UTF-8 cannot be sent to the writer through the referee; the writer's text check is
scored through the interior-zero row and the byte-length rows, and ill-formed text is scored on
the read. The brief's public gate still asks the solver's own test for it.

**Derivation.** Every expected value was derived twice and the two agree on all 54 rows: by an
independent encoder and strict reader written from SPEC-TABLES §3, §4 and §22 at the card's BASE,
and by the repository's own engine (`schema pack` and `schema unpack` on `tables/t04pilot/Note.schema`),
built both at the card's BASE and at the head of the schema repository. A green reference
solution written from the revision 1 brief also answers all 54 rows as expected, unmodified.

**Voided.** Every result of this card on revision 1 (brief
`a436103c8ea339c671eb93b57108a2c912cd54e310573af809262524cbd1b147`, cases
`ef5041ee243554dc1baf67a3703828c6ed32978fbea39ed32dbb31424b1cca5f`): a pass there was a pass on
five requests and is not a pass on this revision; a fail there was scored against a brief that
left the refusal words open.

**Proof** (through `./run.sh --diagnose`, panel 3 regenerated in the proving copy; receipts in
`perfection/receipts/goose2/table-strings-and-bytes/`; the three aimed mutants are in
`mutant-red-new-rows.json`):

- unmodified BASE: fail (gate fail, referee red);
- reference: pass, gate pass, referee green on 54 cases;
- mutant, writer checks removed (no bound, range or text check on encode): fail, first named
  mismatch `case-0016` (a 25-byte title was written), then `case-0017` to `case-0022`; rows 0 to
  15 green;
- mutant, refused writes spelled `refuse wire_damaged`: fail, `case-0016` to `case-0022`;
- mutant, the read keeps an out-of-range `seq`: the public gate passes and the five shared rows
  are green; fail at the referee on `case-0039` (`seq` 1001) and `case-0040` (`seq` -1).
