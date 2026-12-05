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

**Not changed, and why.** The line bridge reports the three packet-end refusals (`past_end`,
`trailing_data`, `nonzero_padding`) to the judge as one reason, so a solution that returns the
wrong one of the three is still accepted. Telling them apart needs a change to
`scoring/tools/line_bridge.py`, which is scorer logic shared by every language of the slot and
outside a single card's fix. The public gate the brief specifies does check each name. The new
cases cover each of the three situations under the new bounds, so a ledger that names them
apart can reuse the same requests.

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
