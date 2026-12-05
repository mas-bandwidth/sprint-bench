# Scala table-scalars r3 review correction, 2026-12-05

**Active whole-card verdict: FIX.** At sprint-bench `4e7a99d33daf39222dcf13de3d337c5310fa2be7`, the brief calls for an `ir.Table` declaration. Schema BASE `eede23fd6889a84c10b2a2fc985c6979ebaa1f25` has no such type. Unit.Tables contains pointers to ir.Struct. The generator checks whether Complete contains the original table pointer, held as an ir.Decl. The reviewer found this discrepancy on rechecking the BASE API.

The [earlier verdict](https://github.com/mas-bandwidth/sprint-bench/blob/09ad40bcdb172f1cf114001e9f03b36a9075230b/audits/w24/independent-reviews/verdicts.tsv) gave the entire card a PASS. Its 31 trusted and seven public observations still agree with the independently computed codec results. The original review SHA-256 was `fa3b5f8d41e6fc31a74fd805f0fbe8d555a9f060a0b3b28af3e1ef1822632dd1`. The corrected review SHA-256 is `4c1b3b907c19c2dd948d33897d6a4c2c11788f5a427636a5f115b40b4b9458fa`.

The independent submission frozen on the r3 brief also passed its public gate and all 31 private cases. Its grade receipt SHA-256 is `392aa8713dce616f723272fe320dc542643cf485f94af83b303094c2f70858ed`. That result remains a recorded solve. The correction applies to the directions a new solver receives.

The active ledger has one Scala r3 row for body `a71a1f11b17ecf3225d8a75ace2e3c34785fe4fcc747fc56d70fef6f367a18ca` and reviewed ledger `10673c1929fbf3cc98c827d7246a5beb3c5215779d6a37255c46800e12acff04`. A later card revision receives its own review.

**Revision 4 received its own PASS** at public source `edf7488b876671c68a26270f8bc2acc835fcdc00`. The reviewer verified the corrected original-pointer requirement against the pinned Go API and ran the public panel checker. Its seven public and 31 trusted cases are byte-identical to those checked in the earlier codec review. The reviewer saw the trusted case data and did not run a new model solve. The r4 review SHA-256 is `33d38523dd6866c7d34ec72132580767d93fc97d82d893cb58f2c05f67f17786`.
