# lobster2/packet-arrays (p07-packet-arrays): revision 2

## Root cause

- The hidden cases used one declaration per shape (`fixed 4` and `counted 2..6`), so a codec with
  the count prefix fixed at three bits passed. No case had an empty list, a counted array from
  zero, a count of another width, a count range with no spare code, or the element boundaries.
- The brief names five refusals, but the line bridge folded `past_end`, `trailing_data` and
  `nonzero_padding` into one ledger reason, so a codec that returned the wrong one of the three
  passed, and the brief did not say which wins when two apply.
- The driver refused a negative element token itself, so the one case with a negative element
  never reached the codec's own range check.
- The brief cited `docs/PACKET-WIRE-ALGORITHM.md` §2.4 for the array rule. At BASE the array rule
  is §2.3 (write) and §3.3 (read); §2.4 is the scalar table. It also gave a rule for
  `Min == Max`, a declaration `docs/SPEC.md` §4.6 refuses to compile, without saying whether the
  codec is called with one, and it cited a driver file that is not in the BASE tree.

## The fix

- `scoring/cases/lobster2/p07-packet-arrays.jsonl`: this card's own ledger, 79 rows. The 21
  shared requests are kept in order (case-0000 to case-0020), each refusal now expected by its
  exact token. 58 rows are added: fixed arrays of 1, 2, 3 and 7 elements; counted `0..6` (the
  empty list both ways, padding, a spare byte, no count at all), `0..1`, `1..2`, `0..3`, `3..10`
  (no spare code), `5..9`, `0..255`, `0..256` and `0..1000`; a spare count code on a packet too
  short for its elements; a spare byte together with set padding bits; element boundaries and a
  negative element.
- `scoring/tools/line_bridge.py`: a row whose params carry `native_reason` is answered with the
  refusal token as the codec gave it (five lines, used by this card's rows only).
- `scoring/lobster2/driver_p07.lobster`: a negative element token is parsed and passed to
  `p07_encode`.
- Brief: citations corrected to §2.3, §2.4, §3.2 and §3.3; the domain of the bounds stated
  (`N >= 1`, `0 <= Min < Max`, `Min` may be 0) in place of the `Min == Max` clause; the order of
  the read refusals spelled out and the statement that the exact token is compared; the negative
  control's damaged byte described plainly; the driver sentence no longer cites a file outside
  the BASE tree. No rule of the wire changed.

## Results voided

Every result for lobster2/packet-arrays on revision 1 (brief `8a1af75a…`, shared ledger
`c6954ac4…`).

## Proof

Receipts under `perfection/receipts/lobster2/packet-arrays/`: the unmodified BASE is fail (gate
fail, referee red); a reference is pass on all 79 cases; mutants of that reference are fail with a
named case. By hand, through the same scorer, each with a green gate: a count prefix fixed at
three bits is red on case-0049 (a new row; it passes the 21 old requests); a codec that reports a
short packet as `trailing_data` and a long one as `past_end` is red on case-0004; a codec that
checks the padding bits before the spare byte is red on case-0005. A codec that reports a count
code above the span as `past_end` when the packet is also short is red on case-0017. A codec that
masks a negative element is red on case-0020 (`mutants-by-hand.json`). The four controls whose
candidate prints no reply line (`control-missing-silent`, `control-duplicate-reply-extra`,
`-verdict`, `-verdict-only`) are red with `case exited nonzero` rather than a hold: the lobster2
runner's warning filter exits nonzero when it filters every line, a runner matter outside this card. Every expected value was derived twice: by an independent
computation from the BASE spec (the packet built as one integer), and by the reference through
the scorer.
