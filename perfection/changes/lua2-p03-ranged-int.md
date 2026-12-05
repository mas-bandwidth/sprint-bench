## lua2/ranged-integers (lua2@p03-ranged-int): revision 2

**Root cause.** The brief requires the slot file to work in two ways (loaded on its own, and
spliced into the generated runtime module) and to handle singletons, spans above 2^31 and the
full 64-bit span in the unsigned domain. The referee observed only part of that: its ten scored
requests used five ordinary bound pairs, none a singleton, none a full span, none where a signed
comparison of offset and span gives the wrong answer; and it only ever loaded the file on its
own, so the helpers the assembled runtime needs were never called by the referee. The brief also
left those helpers unnamed, so nothing outside the solver's own test could call them.

**The fix.**
- Brief: the two runtime helpers are named and specified (`M.putRanged(w, lo, hi, value)`,
  `M.getRanged(r, lo, hi)`, refusing through `M.invalid` / `M.refuse`), and the trial contract
  says the referee uses the file both on its own and assembled. No other requirement changed.
- Ledger: the card has its own complete ledger, `scoring/cases/lua2/p03-ranged-int.jsonl`
  (57 scored rows; the shared slot ledger is untouched). It keeps the ten scored shared rows and
  adds singletons (encode, decode, a byte too many), the full span, spans where only an unsigned
  comparison is right (`[min, max-1]`, `[-1, max]`, `[0, max]`), a 33-bit range crossing zero, the
  32/33-bit boundary, each refusal the brief names (offset above the span, set padding bits,
  too short, too long, `hi < lo`, value outside the range), and packet rows.
- Driver (`scoring/lua2/driver.lua`): a request whose `params` is `{"ranges":"lo:hi,..."}` is a
  packet of ranged fields run through the assembled module (the tree's `runtimeLua` with the slot
  file spliced in before the final `return M`): `decode` reads each field with `M.getRanged` over
  `M.BitReader` and then ends the packet; `encode` writes each with `M.putRanged` over
  `M.BitWriter`. Requests with `min`/`max` are handled exactly as before.

**What it voids.** Every result for lua2/ranged-integers on revision 1.

**Proof.** `perfection/receipts/lua2/ranged-integers/`: the unmodified BASE is red, a reference
is green at gate and referee on all 57 rows, and mutants of the reference are red at the referee
with a named case among the new rows. Every expected value was derived twice: by an independent
computation from the pinned spec, and by the reference through the scorer.
