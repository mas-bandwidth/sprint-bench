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

## js2/floats-and-compressed-floats: revision 3

**Root cause.** Four defects on revision 2.

1. The brief names three wire refusals (`past_end`, `trailing_data`, `nonzero_padding`) and an
   order between them, but the line bridge mapped all three to one ledger reason for this slot,
   so a solution that swapped them, or answered one token for every wire fault, passed every row.
2. Every scored compressed triple gave the same `steps` whether the fold rounded to float32 or
   ran in double, and whether it took `ceil` or `round`: the brief's central arithmetic was not
   discriminated.
3. The brief required the two-field `CompressedProbe` read and write (the second field starts at
   bit 10) but left its surface to the solver, so nothing in the referee reached it; every
   referee row was one field at bit 0.
4. The brief named the referee's driver file, which the solver cannot see at BASE, and cited the
   rounding-to-infinity conformance record one line off.

**The fix.**

- Brief: the probe helpers are pinned as two trial functions, `p04DecodeCompressedProbe(bytes)`
  and `p04EncodeCompressedProbe(boundaryStep, offsetStep)`, with their returns and refusals; the
  order paragraph says "field by field" and gives the probe's order case; the contract opens
  "The referee imports this one module under Node v26 and calls:"; the record is cited at its
  `name` line (`compressed_float.txt:437`).
- Line bridge, p04 only: a request whose params carry `"native_reason": true` is answered with
  the driver's own refusal token (one of the five the brief names), unmapped; a
  `compressed_probe` layout is passed as `decode compressed_probe HEX` /
  `encode compressed_probe BOUNDARY OFFSET`. Rows without the flag, and every other slot, are
  answered as before.
- Driver `scoring/js2/driver_p04.mjs`: the `compressed_probe` layout calls the two probe
  functions and checks their reply shapes.
- Ledger: 84 rows, 78 scored. The nine wire-fault rows now carry `native_reason` and expect
  their own token. New rows: the end-rule order (`e80700` for `[0, 10]` at 0.01 is
  `trailing_data`); triples where the folds differ (`[0, 0.3]` at 0.01: float32 gives 31 steps,
  double and round give 30; `[0, 2.1]` at 0.3: float32 gives 7 steps in 3 bits, double gives 8 in
  4; `[0, 1]` at 0.3: ceil gives 4, round 3); twelve `CompressedProbe` rows (accepted packets,
  either field out of range, the field check before `past_end`, `past_end`, `trailing_data`,
  encode accepted and refused for each field). Every expected value was derived twice: an
  independent rational-arithmetic model of PACKET-WIRE-ALGORITHM §2.1, §2.4, §2.5, §3, §3.3, §3.4,
  and a reference implementation through the scorer.

**What it voids.** Every result for `js2/floats-and-compressed-floats` on revision 2 (brief
`930e4fd9…`, cases `3bb76d48…`): the brief, the suite, the driver and the bridge's p04 answers
changed.

**Proof.** `perfection/receipts/js2/floats-and-compressed-floats/`: BASE is `fail`; a reference
written to this brief is `pass`; one-edit mutants of it are `fail` with named cases on the new
or re-pointed rows: `trailing_data`/`nonzero_padding` swapped, one token for all wire faults,
the fold in double, `round` for `ceil`, the probe's second field read at a byte boundary, the
probe's second field not range-checked.
