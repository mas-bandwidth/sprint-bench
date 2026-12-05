## c2/packet-arrays: revision 2

**Root cause.** The card was scored on the slot-wide ledger of 21 cases, which declares one
array per shape: a fixed `[4]uint16` and a counted `[2..6]uint16`. The brief asks for a codec
over the bounds given in each request (`fixed N N`, `counted MIN MAX`) and names an empty
`[..N]` array, different bounds, a non-byte-aligned prefix and a count checked before any
element is read. None of that was scored: a solution with the count prefix fixed at three
bits, or one that refuses an empty array, passed all 21 cases.

**The fix.** The card has its own ledger, `scoring/cases/c2/p07-packet-arrays.jsonl` (62
cases): the 21 slot-wide rows unchanged, then 41 rows over other declarations.

| declaration | what the new rows check |
|---|---|
| `[1]`, `[3]`, `[7]` | both directions, 0 and 65535, an image longer than one 64-bit word, an empty image (`past_end`), a whole extra byte, a list one element too long |
| `[..5]` | the empty array in both directions (`ok 3 00`), one element, the full array, six elements refused, set padding after an empty array, an extra byte, no count at all, a missing element, the lowest padding bit set, the spare codes 6 and 7 (one of them in an image long enough to hold the elements a missing bound check would go on to read) |
| `[1..2]` | a one-bit count at both endpoints, an empty list refused below the minimum |
| `[3..10]` | a span of 7, where every three-bit code is a count; both endpoints |
| `[..8]` | a span of 8, which takes four bits; the full array and spare code 9 |
| `[5..9]` | the minimum, and spare code 5 |
| `[..300]` | a nine-bit count; one element and a spare code |

The brief is unchanged (same `brief_sha256`); the front matter gains `revision: 2` and the
ledger's `cases_sha256`. The driver is unchanged.

Every expected value was derived twice: by an independent bit-level model of
`docs/PACKET-WIRE-ALGORITHM.md` §§1–3 at the card's BASE, and by a reference solution run
through the scorer. The two agree on all 62 rows.

**Not fixed here.** The brief names three packet-end refusals (`past_end`, `trailing_data`,
`nonzero_padding`). The line bridge reports all three as one reason, so a solution that
answers one of them where another is due still passes. Telling them apart needs a change to
`scoring/tools/line_bridge.py`, which is scorer logic shared by every language of the slot.
The other distinctions are scored: a spare count code against a packet-end refusal, and a
read-side token against the write-side `invalid_value`.

**Voids.** Every result recorded on c2/packet-arrays revision 1, for every model and harness.

**Proof.** `perfection/receipts/c2/packet-arrays/`: the unmodified BASE is `fail` (gate fail,
referee red); the reference is `pass` (gate pass, referee green, 62 cases); mutants of the
reference are `fail` on the new rows by name.

| mutant of the reference | revision 1 ledger | revision 2 |
|---|---|---|
| count prefix fixed at three bits for every counted array | all 21 rows pass | red, first at `case-0044` (`[1..2]`, one element, write) |
| an empty list refused on write | all 21 rows pass | red at `case-0030` (`[..5]`, empty, write) |
| an element of 65535 refused on write (`> 65535` made `>= 65535`; the mechanical mutant of `mutant-red.json`) | all 21 rows pass | red at `case-0021` (`[1]`, 65535, write) |

The two hand-made mutants are recorded in `mutant-new-rows.json`.

## Revision 3

Revision 3 checks each refusal from the native C entry point by its exact name. In particular, a short read, a whole trailing byte and a nonzero terminal padding bit have distinct results. The original public example ledger remains available. Scoring revision 3 requires the exact ledger identified by the card's cases_sha256.
