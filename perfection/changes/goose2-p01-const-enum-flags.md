## goose2/constants-enums-and-flags: revision 3

**Root cause.** The slot ledger of 16 cases left edges the brief names unscored: a decoder that accepts a trailing zero byte, one that admits spare ordinal 5 on read, and an encoder that admits mask 32 each passed all 16 rows. The brief cited §2.4/§3.3 for the constant and reserved rows, which are in §2.2/§3.1.

**The fix.** The card scores `scoring/cases/p01-const-enum-flags.jsonl` (26 cases, pinned by `cases_sha256`): the 16 slot-wide rows unchanged, then:

| case | request | expected | what it catches |
|---|---|---|---|
| case-0016 | decode `451900` | `refuse wire` | a decoder that accepts a whole trailing byte when it is zero (the old trailing row's extra byte was nonzero) |
| case-0017 | decode `a519` | `refuse wire` | the spare-ordinal edge: ordinal 5 (the old row used 6) |
| case-0018 | decode `e519` | `refuse wire` | the top spare ordinal, 7 |
| case-0019 | decode `4d19` | `refuse wire` | the low reserved bit, bit 3 (the old row set only bit 4) |
| case-0020 | decode `4539` | `refuse wire` | padding bit 13 (the old row set only bit 15) |
| case-0021 | decode `4559` | `refuse wire` | padding bit 14 |
| case-0022 | decode `-` (the empty image) | `refuse wire` | an empty packet |
| case-0023 | encode state 2, mask 32 | `refuse invalid_value` | the mask edge on encode (the old row used 34) |
| case-0024 | encode state 3, mask 0 | `ok 13 6500` | state 3 and an all-clear mask on write |
| case-0025 | decode `6500` | `ok 13 3 0` | the same packet on read |

The brief cites `docs/PACKET-WIRE-ALGORITHM.md` §2.2 and §3.1 for the constant and reserved rows and §2.4 and §3.3 for the enum and flags rows.

The brief names each read-side fault as BASE spells it (`trailing_data`, `nonzero_padding`, `past_end`, the const and reserved `REFUSE`, `value_out_of_range` for a ranged value past its span), each with its file and line, and states that this surface reports every one as `wire`; `invalid_value` is cited to `docs/SPEC.md` §5.1. The status codes and the driver are unchanged: the surface has one read-side status, so the faults cannot be told apart by a row.

Every expected value was derived twice: by an independent bit-level model of the BASE wire algorithm (§§1-3), and by the card's reference solution run through the scorer. They agree on every row.

**Voids.** Every result recorded on goose2/constants-enums-and-flags before revision 3, for every model and harness.

**Proof.** `perfection/receipts/goose2/constants-enums-and-flags/`: `base-red`, `reference-green` (26 cases), the controls, and `mutant-new-rows.json`: three hand mutants of the reference (trailing zero byte accepted; ordinal 5 admitted on read; mask 32 admitted on write) each pass all 16 slot-wide rows and are red on the new row that names the fault (case-0016, case-0017, case-0023).
