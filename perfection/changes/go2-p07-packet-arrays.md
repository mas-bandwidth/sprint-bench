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

# go2/packet-arrays (p07-packet-arrays): revision 3

## Root cause

- The brief asks for two codecs: `p07` helpers in the rendered slot template, and the standalone
  `run`. The trial driver built and called only the standalone file, so the template helpers were
  never exercised by the referee: a template that clamps a spare count code, reports the wrong
  refusal, or is missing entirely did not change a single case. The brief named no signature for
  the helpers, so nothing could call them.
- `panel.json` was not regenerated on the revision-2 branch, so the panel still recorded revision 1.

## The fix

- Brief: THE TASK step 1 now gives the four helper signatures (`p07WriteFixedU16`,
  `p07ReadFixedU16`, `p07WriteCountedU16`, `p07ReadCountedU16`, values as `[]uint64`) and the
  `Refused` reasons of the read helpers (`value_out_of_range`, `past_end`); a read helper reads
  only the field and the caller runs the shared `Finish`. A new section, RENDERED TEMPLATE CALL
  SURFACE, says how the referee renders the shared runtime and the slot template as package `main`,
  builds them apart from the standalone file with its own driver, and what it checks.
- `scoring/go2/driver_p07_template.go` and one `scoring/tools/trial_other.py` entry for go2 p07:
  the standalone file is built with the shared token driver as before; the rendered runtime and
  template are built in a separate package as `driver_template`; a request whose token line ends in
  `template` is answered by it.
- `scoring/tools/line_bridge.py` p07: a request with `"surface": "template"` gets the sixth token
  `template`; a request with `"native_reason": true` is compared on the exact native refusal name
  (the same mechanism another language of this slot uses). This replaces revision 2's
  driver-side packet-end check (`scoring/go2/driver_p07.go`, removed): every refusal row of the
  ledger now carries `native_reason`, so the judge itself tells `past_end`, `trailing_data`,
  `nonzero_padding`, `value_out_of_range` and `invalid_value` apart.
- `scoring/cases/go2/p07-packet-arrays.jsonl`: 87 rows. The 61 revision-2 requests are kept in
  order (refusal rows now name the native token); 26 rows are added on the template surface:
  fixed 4 and 1, counted `2..6`, `0..6` (empty), `1..4`, `0..300`, `3..3` and `0..0` in both
  directions; each write refusal (short fixed list, element past `uint16` in both shapes, below and
  above the bounds); and the read refusals (short fixed packet, spare count codes under 3- and
  9-bit counts, a packet too short for its count, a packet too short for its elements).
- `panel.json` regenerated.

## Results voided

Every result for go2/packet-arrays on revisions 1 and 2.

## Proof

Receipts under `perfection/receipts/go2/packet-arrays/`: BASE is fail (gate fail, referee red),
the reference is pass on 87 cases. Mutants of the reference through the same scorer
(`mutants-by-hand.json`): a template read that clamps a spare count code is red on case-0083; a
template read that names a short count `value_out_of_range` passes the gate and is red on
case-0085; a template with no helpers fails the build, so every case; a standalone codec that swaps
`trailing_data` and `nonzero_padding` is red on case-0005. Every expected value was derived twice:
an independent computation from the BASE spec and the reference through the scorer.
