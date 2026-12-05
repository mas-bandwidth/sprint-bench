# python2/packet-structs-and-unions: revision 2

## Root cause

The brief names five writer refusals (`invalid_value` for a LEAD of 32, an A of 2048 on the taken
side, a TAG of 3 on encode, an arm past its width, a TAIL past its width) and four reader refusals.
The shared slot ledger `scoring/cases/p08-packet-structs-unions.jsonl` scored 16 requests: five
successful writes, five successful reads and six refused reads, all on mid-range values. It held no
refused write at all, no field at its minimum or maximum, no `ArmsDisagree` read refusal other than
one short packet, and no read whose bad tag sits in a short or an over-long packet. A codec that
masks every write argument to its field width instead of refusing, or one that never checks the
writer's domain, scored green.

## The fix

The card has its own complete ledger, `scoring/cases/python2/p08-packet-structs-unions.jsonl`
(50 rows, pinned by `cases_sha256` in the card's front matter). It keeps the 16 shared rows
unchanged, in order, and adds 34:

- writes at the field boundaries of both layouts (all zero, all maximum, each arm, a wide arm with
  only its top bit set);
- refused writes, `invalid_value`, on each live branch: LEAD 32 (both layouts), A 2048 with FLAG 1,
  B 8 with FLAG 0, TAIL 128 on either `ArmsDisagree` path, a narrow arm of 8, a wide arm of 2^37,
  TAIL 2048 after the None arm and after the wide arm;
- reads at the field maxima of each path;
- refused reads: `trailing_data` on both `ArmsDisagree` paths and after the wide arm, `past_end` on
  an empty packet (both layouts), on a one-byte `ArmsDisagree` packet and on a narrow-arm packet
  short of its tail, `nonzero_padding` after the narrow arm and after the None arm, and
  `value_out_of_range` for a TAG of 3 in a one-byte packet and in an over-long packet (decoding
  stops at the tag, so neither is `past_end` or `trailing_data`).

The brief body is unchanged. The shared ledger is unchanged, so other languages of this slot are
not affected.

Not covered by the referee: a TAG of 3 on encode. The public line transport
(`scoring/tools/line_bridge.py`) cannot express an encode request whose union tag is outside 0..2,
so that one writer refusal stays proved only by the card's public gate.

No untaken-side value outside its width is sent on encode: the brief requires a refusal only for
the taken side, and every row keeps the untaken `ArmsDisagree` argument inside its width.

## What this voids

Every result for `python2/packet-structs-and-unions` on revision 1 (the shared 16-row suite).

## Proof

Every expected value was derived twice: by an independent computation from
`docs/PACKET-WIRE-ALGORITHM.md` at BASE (§1.1, §2.4, §2.6, §3, §3.5), and by a reference
implementation run through this repository's scorer. Receipts are in
`perfection/receipts/python2/packet-structs-and-unions/`: BASE is red, the reference is green on
all 50 cases, and mutants of the reference are red at the referee on the new rows (a writer that
masks instead of refusing fails at the first refused write, `case-0024`).

## Revision 3

The token adapter forwards the reserved tag with a zero arm placeholder. The candidate encoder supplies the refusal. The card declares the digest of the scoring ledger, and the prior public example ledger remains available.
