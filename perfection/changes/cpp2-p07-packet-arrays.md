## cpp2/packet-arrays, revision 2

**Root cause.** The brief asks for a codec over variable bounds ("Exercise different bounds, an
empty [..N] array, both counted endpoints, a non-byte-aligned prefix"), and the referee scored it
on the slot-wide ledger, whose 21 cases use exactly two declarations: `fixed 4 4` and
`counted 2 6`. A solution that hard-coded a three-bit count prefix, or that never handled a
zero minimum, a prefix of another width, a byte-aligned prefix or an array longer than one
64-bit word, passed. The brief also left the domain of the bounds unstated.

**Fix.**

- The card has its own ledger, `scoring/cases/cpp2/p07-packet-arrays.jsonl` (56 cases). The first
  21 are the slot-wide rows, unchanged and in the same order. The 35 new cases add fixed arrays
  of 1, 3 and 9 elements, and counted arrays over `[0..6]`, `[0..1]`, `[3..4]`, `[10..12]`,
  `[1..8]`, `[0..255]` and `[0..1000]`: count widths of 1, 2, 3, 8 and 10 bits, empty arrays in
  both directions, both endpoints, uint16 extremes, a spare count code on a packet too short to
  hold its elements (the count check comes first), a cut count, an empty image, set padding,
  a trailing byte, and write refusals for a count below, a count above and an element above
  65535 under the new bounds.
- The brief gains two sentences in "Fixed and counted packet arrays of uint16": N is at least 1,
  MIN is below MAX and may be 0, the bounds differ between requests, and the count width is
  derived from each request's bounds (`docs/SPEC.md` §4.6 at BASE: `[N]T` with N < 1 and
  `[Min..N]T` with Min ≥ N do not compile, so no case uses them).
- Front matter: `revision: 2`, `cases_sha256` of the new ledger.

(The packet-end refusal names, left open in revision 2, are checked from revision 3: see below.)

**Voids.** Every result for cpp2/packet-arrays on revision 1 (brief
`64fe275a92eb6de609b1475f551ddf6e96151ee317865beba79b976569c33ef9`, cases
`c6954ac45f592ab8caf84947a36f2b051035755737ef8a838b8213dfd4b80ccc`).

**Proof.** Every expected value was derived twice: by an independent bit-level computation from
`docs/PACKET-WIRE-ALGORITHM.md` §§1–3 at BASE, and by a reference implementation scored green on
all 56 cases through `./run.sh`. Receipts in `perfection/receipts/cpp2/packet-arrays/`: the
unmodified BASE is fail (gate fail, referee red), the reference is pass (gate pass, referee green,
56 cases), and the mutant is fail with the named case `case-0029`, one of the new cases. That
mutant (a decimal parser that rejects a leading `0` digit, so a zero minimum is refused) was
green at the referee on revision 1. A second mutant that fixes the count width at three bits
passes all 21 slot-wide cases and is red on eleven of the new ones, first at `case-0037`.

## cpp2/packet-arrays, revision 3

**Root cause.** The brief names three distinct refusals for a packet that ends wrongly
(`past_end`, `trailing_data`, `nonzero_padding`). The line bridge reports all three to the judge
as one reason, and the token driver passed the header's reply through, so a solution that
returned the wrong one of the three, or one name for all three, was accepted on every such case.

**Fix.**

- cpp2 p07 has its own driver, `scoring/cpp2/driver_p07.cpp` (selected by one adapter entry in
  `scoring/tools/trial_other.py`). It is the token driver plus one check: from its own copy of the
  request it computes which packet-end refusal the brief assigns (bounds, count code, packet
  length; `docs/PACKET-WIRE-ALGORITHM.md` §3 `END` at BASE), and when the header returns another
  of the three it passes on a token the bridge does not know, which fails the case. Accepted
  packets, write refusals and `value_out_of_range` are untouched. The bridge and the slot-wide
  ledger are unchanged, so no other language is affected.
- The ledger grows from 56 to 68 cases (the first 56 unchanged, same order). The 12 new cases
  take one valid `[1..8]` packet and refuse it each way in turn: cut by a byte, a set padding
  bit, the top padding bit, a whole extra zero byte, a set padding bit together with an extra
  byte (the whole-byte rule is checked first), and a count that asks for one more element than
  the packet holds. The same is done for a fixed array (cut, extra byte), a byte-wide count
  (cut element, extra byte after an empty array) and a ten-bit count (set padding and an extra
  byte after an empty array). With the 10 earlier wire cases that is 9 `past_end`, 7
  `trailing_data` and 6 `nonzero_padding` cases, each satisfied only by its own token.
- The brief says the whole-byte check comes first and that exactly one refusal fits each
  refused packet and is checked.
- Front matter: `revision: 3`, `cases_sha256` of the new ledger.

**Voids.** Every result for cpp2/packet-arrays on revisions 1 and 2.

**Proof.** The refusal name of every refused read was derived twice (the independent bit-level
computation, and the reference implementation's own reply through the plain token driver: 68 of
68 agree) and a third time by the new driver. Receipts in `perfection/receipts/cpp2/packet-arrays/`:
BASE is fail, the reference is pass on 68 cases, and `mutants-by-hand.json` records four
swapped-refusal mutants of the reference, each fail with a named case and each green under the
old token driver: `trailing_data` and `nonzero_padding` swapped, `past_end` and `trailing_data`
swapped, `past_end` and `nonzero_padding` swapped, and `past_end` returned for all three.

## Revision 4

The candidate now runs with the shared token driver. The parent compares the returned native refusal against the declared observation. All formerly generic refusals on this card require their exact native token. Each of the 68 existing requests retains its input and order. This replaces revision 3 and voids its results.
