# Perfection records

A card in `cards/` is **proven** (docs/README.md). A card is **perfected** only when every item
of the bar below holds and is recorded, with evidence, in `perfection/<language>/<feature>.json`.
A record is never a bare yes: each item carries pointers to receipts in this directory or to a
named run, and `python3 perfection/check.py` refuses a `pass` without them. The records are kept
apart from the brief (a solver is given only the card body) and outside `scoring/`, so writing
one changes neither the panel digest nor the scorer digest.

## The bar

1. **proved** — on the current rules, through this repository's scorer (`./run.sh`): the
   unmodified BASE is not green (a build-error red where the stub does not build against the
   driver; a missing-output hold where the stub raises and prints nothing), a reference is
   green at gate and referee, and at least one mutant of
   that reference is red at the referee with a named mismatch. The reference tree is never
   committed; the record holds its file digests and where it came from.
2. **judge_isolation** — the verdict is decided outside the submission's process, shown by four
   controls through the scorer for the card's language family: good → green; wrong → red with a
   named mismatch; missing output → hold; duplicate result → hold.
3. **completable** — at least one model solved the card from the card text alone, on record
   (`perfection/runs/*.tsv`, bound by the brief's digest). These are flash/pro tier cards to throw
   into a sprint and expect completed: discrimination between models is not required and not
   wanted. A card that models repeatedly get WRONG is suspect and is checked for a flaw. A FAIL is
   an attempt that finished on its own and was red, always named by kind: `mismatch`,
   `build-error`, `case-exit` or `malformed-reply`; all four are fails in model results. Two wrong
   outputs (`mismatch` or `malformed-reply`) mark the card suspect. Holds (including `harness-reply`: the harness
   never handed code to the scorer, e.g. a reply that is not JSON) and timeouts are never fails and
   never evidence against a card. Only a witnessed `mismatch` is a card-proof witness
   (item 1's mutant-red); the other fail kinds never prove a card.
4. **independent_review** — every awake AI (stella, johnny, rowan; emma when hers land, never
   blocking) reads the card cold (brief, gate, the scored cases and driver, the BASE tree, a
   reference when one exists) and passes it on the exact current revision: it tests what it
   claims, leaks no answer, is unambiguous and fair, and depends on nothing outside itself.
5. **no_open_defect** — no open defect or suspect from any run, review or audit; each defect
   found is fixed, and the fixed revision is proved again (item 1).

A record is bound to one card revision: `brief_sha256`, `cases_sha256` and `scoring_sha256` must
match the tree, or the record is stale and counts for nothing.

## Layout

- `perfection/records/<language>/<feature>.json` — one record per card, written only by `check.py build`.
- `perfection/PERFECTION.md` — the counts and the per-bar-item table for every card.
- `perfection/reviews/verdicts.tsv` — one row per reviewer verdict, bound to brief digests; `served-briefs.tsv`
  (the public and the privately served digest of every brief), `scored.tsv`, `held.tsv`.
- `perfection/receipts/` — scorer verdict lines and control receipts the records point to.
- `perfection/reviews/` — the independent reviews, one file per batch.
- `perfection/runs/` — per-attempt tables of the solve runs made for items 1 and 3.
- `perfection/check.py` — `build` derives every record from the evidence; `check` fails when a record and
  its evidence disagree. **approved** = three reviews on the exact revision + item 1; **perfected** = all five.
