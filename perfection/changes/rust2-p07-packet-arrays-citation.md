## rust2/packet-arrays (rust2@p07-packet-arrays): revision 3

**Root cause.** The brief introduced its token grammar with "The driver speaks
`tools/line_bridge.py`'s token line". That file is not in the tree at the card's BASE (it is
the referee's own file), so the sentence pointed outside the card. The token grammar that
followed it was complete without the file.

**The fix.** Brief only; the ledger, the driver and the scorer are unchanged. The sentence now
begins "The referee's driver passes the request as a token line" and names no file. Everything
after those words, the grammar included, is byte for byte the same. `revision: 3`. No
requirement changed. Revision 2 of this card (its own ledger and two corrected
sentences) is otherwise carried as it was.

**What it voids.** Every result for rust2/packet-arrays on revision 2.

**Proof.** `perfection/receipts/rust2/packet-arrays/`: the unmodified BASE is not
green, a reference is green at gate and referee on every row, and a mutant of the reference is
red at the referee with a named case (`case-0008`, a mismatch), scored against the card
ledger its front matter pins (`cases_sha256`). The change of words changes no behaviour.
