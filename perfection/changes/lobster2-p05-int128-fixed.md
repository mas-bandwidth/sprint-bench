## lobster2/128-bit-integers-and-fixed-point (lobster2@p05-int128-fixed): revision 2

**Root cause.** The slot's shared ledger scores two rows where `encode uint128` is handed a
negative decimal and a decimal above `2^128 - 1`, and expects `refuse invalid_value` for both.
The revision 1 brief gave the rule only in general words (a write-side value outside its domain)
and named the `int128` and fixed cases but not the bare `uint128` one. A reader could take a bare
`uint128` to have no write refusal at all, since it has no declared bounds; a solution that wraps,
truncates or encodes zero for such a token is red on those two rows.
The brief also said the driver speaks the token line of `tools/line_bridge.py`. That file is
not in the tree at the card's BASE (it is the referee's own file), so the sentence pointed outside
the card. The token grammar that followed it was complete without the file.

**The fix.** Brief only; the ledger, the driver and the scorer are unchanged.
- The explicit statement is added in a bullet directly under the status table of the trial driver contract: a write outside its domain refuses as
  `invalid_value`, for an `int128` value below `MIN` or above `MAX`, a `uint128` value below zero
  or above `2^128 - 1`, and a fixed raw outside its raw bounds; `p05_encode_uint128` is handed `value` as the canonical base-10 token itself, a string of any length, so `-1` and
  `340282366920938463463374607431768211456` (`2^128`, a 129-bit value) both arrive and both
  return status `5`; neither wraps, clamps nor truncates.
- The driver sentence now begins "The referee's driver passes the request as a token line" and
  no longer names a file. The grammar after it is byte for byte the same.
- `revision: 2`. No requirement changed: the two rows were already scored, and the six other
  languages' briefs for this slot already state the same rule.

**What it voids.** Every result for lobster2/128-bit-integers-and-fixed-point on revision 1.

**Proof.** `perfection/receipts/lobster2/128-bit-integers-and-fixed-point/`: the unmodified BASE is red (the gate fails; the referee's build of the stub against its driver fails); a
reference is green at gate and referee on all 31 rows, refusing both `uint128` write rows as
`invalid_value`; mutants of the reference are red at the referee with a named case. A further
mutant made for this change, the reference with only its `encode uint128` domain check removed,
is red with named mismatches on exactly the two rows, `case-0006` (a negative value) and
`case-0007` (a value above `2^128 - 1`): expected `refuse invalid_value`, got an accepted
128-bit packet. That mutant still passes the reference's own public gate, so the two referee rows are what catch it.
