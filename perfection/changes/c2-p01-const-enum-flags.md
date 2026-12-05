## c2/constants-enums-and-flags: revision 2

**Root cause.** The slot ledger of 16 cases left edges the brief names unscored: a decoder that accepts a trailing zero byte, one that admits spare ordinal 5 on read, and an encoder that admits mask 32 each passed all 16 rows. The C11 token driver included only `<stddef.h>`, `<stdio.h>` and `<stdlib.h>` before the slot header, while the brief says every generated unit header includes the slot headers after `c2_runtime.h`: a header relying on that order built in the solver's gate and failed the referee build.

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

`scoring/c2/driver_tokens.c` now includes `<stdint.h>` and `c2_runtime.h` before the slot header when built as C11, as every generated c2 unit header does. The C++ build of the same file is unchanged.

Every expected value was derived twice: by an independent bit-level model of the BASE wire algorithm (§§1-3), and by the card's reference solution run through the scorer. They agree on every row.

**Voids.** Every result recorded on c2/constants-enums-and-flags before revision 2, for every model and harness.

**Proof.** `perfection/receipts/c2/constants-enums-and-flags/`: `base-red`, `reference-green` (26 cases), the controls, and `mutant-new-rows.json`: three hand mutants of the reference (trailing zero byte accepted; ordinal 5 admitted on read; mask 32 admitted on write) each pass all 16 slot-wide rows and are red on the new row that names the fault (case-0016, case-0017, case-0023).

The include order, shown on the reference with two file-scope typedefs added that use `c2_status` and `uint8_t`, relying on `c2_runtime.h` the way a generated unit provides it: with the revision 1 driver the referee is red at the build (`build-error`); with this driver it is green on all 26 cases.
