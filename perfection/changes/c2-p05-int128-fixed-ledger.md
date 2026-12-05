## c2/128-bit-integers-and-fixed-point (c2@p05-int128-fixed): revision 2

**Root cause.** The slot's case ledger (31 rows) let several wrong codecs pass. No accepted row
sat on an inclusive bound of a range with wire bits (no read at offset 0 or at offset equal to the
span, no write of exactly MIN or MAX), so a codec treating MAX as exclusive passed. No span was a
power of two or one below it, so a width computed as ceil(log2(span)) or as bitlen(span + 1)
passed. No row carried two faults, so the order the brief names (the field read, then END; within
END a whole byte left before the unused bits) was unscored. `trailing_data` was scored only on
bare uint128; a ufixed raw value never reached 2^127; several layouts were refused on one write side
only; `past_end` was never scored on int128 or fixed; no ufixed read went above its span. The brief's
order sentence, where it had one, did not say that a whole extra byte wins over padding bits.

**The fix.** 44 rows are added to the slot's ledger, 75 in all, each derived twice (an independent
model of SPEC 4.3/4.6 and PACKET-WIRE-ALGORITHM 2.1, 2.4, 3.2, 3.3 and END, and serialize.py and the
two-lane serialize.lua at the pinned schema commits): accepts at both bounds both ways on int128,
fixed with F > 0 and ufixed; spans of exactly 2^64 and 2^65 - 1 (65 bits), 2^6, 2^7 - 1 and a raw
span of 2^k with F > 0; a one-bit span; range before padding, range before trailing data and
trailing data before padding; trailing data on every ranged layout and on zero-bit fields; write
refusals below MIN and above MAX on every layout; a ufixed read above its span; `past_end` on int128
and fixed; ufixed raw values at and above 2^127 in a 128-bit field; the uint128 write domain at
2^128 and -1. The card pins its ledger with `cases_sha256`.
The paragraph on refusals now comes from the same shared text as cpp2 and moo2: it names the bare uint128 write refusal (a negative decimal and one above 2^128 - 1 both reply `refuse invalid_value`, handed in as the decimal token itself) and states the refusal order: the field read first, so `past_end` and then `value_out_of_range` win over the end checks; END then refuses a whole byte left after the field as `trailing_data` before it checks the final byte's unused bits for `nonzero_padding`.

**What it voids.** Every result for c2/128-bit-integers-and-fixed-point on an earlier revision.

**Proof.** `perfection/receipts/c2/128-bit-integers-and-fixed-point/`, scored with the pinned 75-row ledger installed: the unmodified BASE is fail (gate fail, referee red); a reference is pass on all 75 rows; a mechanical mutant is red with a named case; two hand mutants of the reference are red at `case-0031`, the first added row (offset equal to a 2^64 span): `mutant-excl-max-red` (an offset equal to a nonzero span refused) and `mutant-ceil-log2-red` (the width taken as ceil(log2(span))). Both pass every one of the 31 earlier rows by construction.
