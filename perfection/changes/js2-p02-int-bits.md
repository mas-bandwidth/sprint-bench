# js2/integer-bits, revision 2

## Root cause

The brief asks for a codec over any list of field widths in `[1, 64]` and names three distinct
decode refusals (`past_end`, `trailing_data`, `nonzero_padding`). The referee measured less than
that:

- all six rows of the shared `p02-int-bits` ledger use one width list (9, 33, 64, 32, 64), so a
  solution fixed to that list, or wrong for other shapes, could pass;
- the line bridge folds the three wire tokens into one ledger reason, and the driver passed any of
  the three through, so a solution that answered every damaged packet with the same token passed;
- there was no `trailing_data` row at all, and the one padding row left exactly two unused bits.

## The fix

- `scoring/cases/js2/p02-int-bits.jsonl`: the card's own ledger, 48 rows. The six shared rows are
  kept unchanged; 42 rows add eleven more width lists (one field to nine, widths 1 to 64, sums on
  and off a byte boundary) in both directions, all-ones patterns on read, a value past double
  precision, each decode refusal on several shapes (short by a byte, empty, a byte over, a byte
  over with padding set, the lowest and the highest unused bit), and write refusals of `2^N` in
  `N` bits at several widths and field positions, with the maxima accepted.
- `scoring/js2/driver_p02.mjs`: for a refused decode the driver now requires the one token the
  brief's rule assigns to that packet (by its length: short, long, or exact with padding set). Any
  other token is reported as `wrong_refusal_token`, which no row expects.
- The brief gains one sentence in the trial driver contract saying the referee uses other width
  lists and requires the exact refusal token. Nothing else in the brief changed.

## Results voided

Every result recorded on revision 1 of this card. A revision 1 pass was measured on six
observations of one width list with the refusal tokens unchecked.

## Proof

Receipts in `perfection/receipts/js2/integer-bits/` (all on revision 2, 48 cases):

- `base-red.json`: the unmodified BASE is fail (gate fail, referee red).
- `reference-green.json`: a reference solution is pass (gate pass, referee green, 48 of 48).
- `mutant-red.json` and the control receipts: the standard bar controls.
- `mutant-red-new-rows.json`: two mutants of the reference that pass the public gate and the six
  old rows. One answers every damaged packet outside the public vector with a single token: red
  on case-0031, 0032, 0033, 0035, 0036, 0039. One checks padding only when two bits are left over:
  red on case-0031, 0032, 0035, 0036.

Every expected value was derived twice: by an independent bit-list encoder and decoder written
from `docs/PACKET-WIRE-ALGORITHM.md` §1.1, §1.4 and §3 at BASE (it reproduces both public vectors
and the six shared rows byte for byte), and by the reference solution run through the scorer.

## Revision 3

The native decoder receives its own copy of the request widths. It may consume that array while reading. The driver checks the returned field values, bit count and refusal against the layout in the original request. This fixes a false rejection of a decoder that consumed both widths in the public two-field example. The 48 case records and the brief body are unchanged.

## js2/integer-bits: revision 4

**Root cause.** The card's private case ledger was published, so its cases no longer test anything
a solver could not have read.

**The fix.** A fresh ledger of 49 cases, kept with the private referee and pinned by the card's
`cases_sha256`. It covers the same classes as before (the declared ProbeBits shape and eleven other
width lists in both directions, all-ones reads, `past_end`, `nonzero_padding` and `trailing_data`
on several width lists, writes refused at and accepted below `2^N` at several widths and
positions) with new values, and no request in it, compared by operation, widths and values or
bytes, occurs in any earlier ledger of this slot, in this repository's history or among the
brief's public vectors and worked examples. The brief and the driver are unchanged.

**What it voids.** Every result for js2/integer-bits on revision 3.

**Proof.** Every expected value was derived twice: an encoder and decoder written from
PACKET-WIRE-ALGORITHM at BASE, and a reference implementation through the scorer, which is pass
on every case. Mutants that give one refusal token for every bad packet, that misjudge the
padding, or that skip the width check on write are fail with a named case. The receipts are kept
with the private referee.
