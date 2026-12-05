## c2/table-scalars: revision 4

**Root cause.** The C11 token driver included only `<stddef.h>`, `<stdio.h>` and `<stdlib.h>` before the slot header. The brief says every generated unit header includes the slot headers after `c2_runtime.h`, and the solver's gate compiles them in that order, so a header relying on it passed the gate and failed the referee build.

**The fix.** `scoring/c2/driver_tokens.c` includes `<stdint.h>` and `c2_runtime.h` before the slot header when built as C11 (the C++ build is unchanged). The brief and the ledger are unchanged.

**Voids.** Every result recorded on c2/table-scalars before revision 4: a build failure there may have been this include order.

**Proof.** `perfection/receipts/c2/table-scalars/`: the unmodified BASE is `fail` and the reference is `pass` with the new driver. On this branch the card's pinned `cases_sha256` (05a18b2a…) is not the digest of `scoring/cases/c2/t01-table-scalars.jsonl` (261d271b…), so the scorer holds the card; that pin is left to the card's own revision. With the pin set to the present ledger in a scratch copy only, BASE is `fail` and the reference is `pass` with the new driver.
