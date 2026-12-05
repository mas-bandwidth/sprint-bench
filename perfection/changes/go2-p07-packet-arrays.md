# go2/packet-arrays (p07-packet-arrays): revision 2

## Root cause

- The hidden cases used one bound set per shape (`fixed 4` and `counted 2..6`), so a codec with the
  count width or the element count fixed at those values passed. No case had an empty list, a
  counted array from zero, equal bounds, a byte-wide or wider count, a count range with no spare
  code, or the element boundaries 0 and 65535.
- The brief names three packet-end refusals (`past_end`, `trailing_data`, `nonzero_padding`), but
  the line bridge folds them into one ledger reason, so a codec that returned the wrong one of the
  three passed.
- The brief cited `docs/PACKET-WIRE-ALGORITHM.md` §2.4 for the array rule. At BASE the array rule is
  §2.3 (write) and §3.3 (read); §2.4 is the scalar table. §2.3 also says the schema language
  rejects a counted array with equal bounds, while the brief asks for zero count bits when
  `Min == Max` without saying the trial surface takes such bounds.
- The negative control's description of the damaged byte was hard to read.

## The fix

- `scoring/cases/go2/p07-packet-arrays.jsonl`: this card's own ledger, 61 rows. The 21 shared rows
  are kept unchanged and in order (case-0000 to case-0020); 40 rows are added: fixed arrays of 1
  and 7 elements, element boundaries, a too-long and an empty fixed list, an element that only
  fits after masking; counted `0..6` (empty list both ways, one element, spare code on a short
  packet, padding, a short packet); `2..6` with an empty packet, an empty list and the lowest and
  highest spare codes; `1..4` (no spare code); `0..1`; `0..255`; `0..300`; and equal bounds
  `3..3` and `0..0` in both directions with their refusals.
- `scoring/go2/driver_p07.go` (selected for this card in `scoring/tools/trial_other.py`): the
  token driver, plus a check that a returned packet-end token is the one the brief assigns to the
  request. Another of the three is passed to the bridge as an unknown token, which fails the case.
- Brief: the section citations corrected to §2.3, §2.4 and §3.3; one paragraph stating that the
  helpers and `run` accept equal counted bounds (zero count bits, an empty packet for `0..0`);
  public vectors for the empty list read back and for equal bounds; the order of the refusals
  spelled out, and the statement that the referee requires the exact token; the negative control
  reworded. No rule of the wire changed.

## Results voided

Every result for go2/packet-arrays on revision 1 (brief `bc1ff43a…`, shared ledger `c6954ac4…`).
A revision-1 pass does not carry over: the kept revision-1 reference is red on revision 2
(case-0057, `encode counted 0 0 -`: it printed an empty token for the empty packet where the
contract requires `-`).

## Proof

Receipts under `perfection/receipts/go2/packet-arrays/`: the unmodified BASE is fail (gate fail,
referee red); a reference is pass; mutants of that reference are fail with a named case. By hand,
through the same scorer: a count width fixed at 3 bits is red on case-0040 (a new row), the
revision-1 reference is red on case-0057 (a new row), and a codec that reports a long packet as
`past_end` is red on case-0005 through the driver's token check. Every expected value was derived
twice: by an independent computation from the BASE spec (the packet built as one integer), and by
the corrected reference through the scorer.
