## js2/floats-and-compressed-floats: revision 2

**Root cause.** Three defects on revision 1.

1. The trial contract stated the float decode order twice and the two did not agree: the
   per-function lines gave `trailing_data` to every over-long packet, while the order paragraph
   gives the field check first (an over-long packet holding a non-finite pattern is
   `non_finite_float`). No scored case held both faults, so either reading passed.
2. The brief requires `p04DecodeCompressed` to refuse a step whose decoded value rounds to an
   infinity as `non_finite_float` (conformance record
   `compressed-float-refuse-decode-rounding-to-infinity`), but the js2 trial driver did not accept
   that token from the compressed decode: a correct reply made the driver exit nonzero, so the
   rule could not be scored, and the per-function line did not list the token.
3. The shared suite scored 14 cases with a single compressed declaration (`[0, 10]` at 0.1): no
   second declaration, no float32-fold witness, no 32-bit field, no end-rule case, no case with
   two faults in one packet. The brief also said the trial passes only "positive" triples while
   its own public vectors use a negative `min`.

**The fix.**

- Brief (smallest edits): the float32 and float64 decode lines now say `trailing_data` applies
  when the pattern is finite; the compressed decode line lists `non_finite_float`; the order
  paragraph places the compressed non-finite check after `value_out_of_range` and gives two
  worked two-fault packets; the last section says what the function returns, names the
  declaration and neighbour of the pinning records, and no longer "supersedes" text above it;
  "finite, positive triples" became "finite triples with `max > min` and `resolution > 0`".
  No requirement was added: each sentence restates what revision 1 already required somewhere.
- Driver `scoring/js2/driver_p04.mjs`: `non_finite_float` is accepted as a compressed-decode
  refusal (one token added to one list).
- Ledger: the card's own `scoring/cases/js2/p04-floats-compressed.jsonl`, 62 rows, 56 scored
  (the 20 shared rows, all re-derived, plus 42). New coverage: float32/float64 top finite
  exponent and sign-bit patterns, signalling and negative non-finite patterns; short, empty and
  over-long float packets, with and without a non-finite pattern; four more compressed
  declarations (`[-100, 100]` at 0.01, `[-1, 1]` at 0.001, `[0, 0.3]` at 0.1 as the float32-fold
  witness, `[0, 8388609]` at 1), the high clamp as a 32-bit field (`[0, 10000000000]` at 1),
  the end rule and its order after the range check, and the decode that rounds to infinity with
  its finite neighbour and its out-of-range neighbour.
  Every expected value was derived twice: by an independent computation from
  `docs/PACKET-WIRE-ALGORITHM.md` §2.1, §2.4, §2.5, §3, §3.3, §3.4 at BASE (float32 steps in
  exact rationals rounded once), and by a reference implementation through the scorer.

**What it voids.** Every result for `js2/floats-and-compressed-floats` on revision 1 (brief
`03e15ab5…`, shared cases `c4567d39…`): the brief, the suite and the driver all changed.

**Proof.** `perfection/receipts/js2/floats-and-compressed-floats/`: BASE is `fail` (gate fail,
referee red); the reference is `pass`; mutants of the reference are `fail` with named cases on
the new rows (trailing-data test before the finite test; the fold without its last float32
rounding; the compressed decode without the finite check); the four isolation controls.
