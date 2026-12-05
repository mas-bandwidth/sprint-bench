## rust2/128-bit-integers-and-fixed-point (rust2@p05-int128-fixed): revision 2

**Root cause.** The brief introduced its token grammar with "The driver speaks
`tools/line_bridge.py`'s token line". That file is not in the tree at the card's BASE (it is
the referee's own file), so the sentence pointed outside the card. The token grammar that
followed it was complete without the file.

**The fix.** Brief only; the ledger, the driver and the scorer are unchanged. The sentence now
begins "The referee's driver passes the request as a token line" and names no file. Everything
after those words, the grammar included, is byte for byte the same. `revision: 2`. No
requirement changed.

**What it voids.** Every result for rust2/128-bit-integers-and-fixed-point on revision 1.

**Proof.** `perfection/receipts/rust2/128-bit-integers-and-fixed-point/`: the unmodified BASE is not
green, a reference is green at gate and referee on every row, and mutants of the reference are
red at the referee with a named case (`case-0004`, a mismatch). Every verdict is the one the
revision 1 receipts held: the change of words changes no behaviour.
