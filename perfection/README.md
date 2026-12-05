# Perfection records

A card in `cards/` is **proven** (docs/README.md). A card is **perfected** only when every item
of the bar below holds and is recorded, with evidence, in `perfection/<language>/<feature>.json`.
A record is never a bare yes: each item carries pointers to receipts in this directory or to a
named run, and `python3 perfection/check.py` refuses a `pass` without them. The records are kept
apart from the brief (a solver is given only the card body) and outside `scoring/`, so writing
one changes neither the panel digest nor the scorer digest.

## The bar

1. **proved** — on the current rules, through this repository's scorer (`./run.sh`): the
   unmodified BASE is red, a reference is green at gate and referee, and at least one mutant of
   that reference is red at the referee with a named mismatch. The reference tree is never
   committed; the record holds its file digests and where it came from.
2. **judge_isolation** — the verdict is decided outside the submission's process, shown by four
   controls through the scorer for the card's language family: good → green; wrong → red with a
   named mismatch; missing output → hold; duplicate result → hold.
3. **solvable_discriminating** — in the run history on the card's current revision, at least one
   model solved it from the card text alone, and at least one finished attempt (any model, any
   named harness) is a fail. Per-model counts are recorded as pass / fail / hold / timeout. A
   timeout or a hold is never a fail and is never evidence for or against a card.
4. **independent_review** — a reviewer with no context but the card (brief, public gate, the
   referee's cases and driver, the BASE tree, and a reference when one exists) confirms that it
   tests what it claims, leaks no answer in the brief or the BASE, is unambiguous and fair, and
   depends on nothing outside itself.
5. **no_open_defect** — no open defect or suspect from any run, review or audit; each defect
   found is fixed, and the fixed revision is proved again (item 1).

A record is bound to one card revision: `brief_sha256`, `cases_sha256` and `scoring_sha256` must
match the tree, or the record is stale and counts for nothing.

## Layout

- `perfection/<language>/<feature>.json` — one record per card (schema: `perfection/schema.json`).
- `perfection/receipts/` — scorer verdict lines and control receipts the records point to.
- `perfection/reviews/` — the independent reviews, one file per batch.
- `perfection/runs/` — per-attempt tables of the solve runs made for items 1 and 3.
- `perfection/check.py` — validates every record against the tree and writes `PERFECTION.md`.
