# Stella's independent card reviews

[verdicts.tsv](verdicts.tsv) uses the seven columns consumed by sprint-bench perfection/check.py at d573de10. The bound brief digest covers every byte after the card file's front matter. The bound case digest identifies the ledger reviewed. [pins.tsv](pins.tsv) also records the full card-file digest, public source commit, BASE, card revision and the stock public ledger digest. A reviewed private case set and the shared stock ledger can have different digests.

These are independent card reviews. The source column describes the evidence consulted for each review. Several reviewers read private cases and reference code. A passing review alone supplies no independent solve, deployment result or model completion time. A fix applies to the revision named. Older verdicts remain available beside the review of a later revision.

The ledger is an import source for the coordinator's perfection/reviews/verdicts.tsv. The checker matches new decisions when the corresponding brief and ledger pins are present in its scoring tree.

The [2026-12-05 Scala r3 correction](correction-2026-12-05-scala-r3.md) preserves the earlier arithmetic review and the passing frozen solve. The active review table contains the corrected whole-card decision on that revision.
