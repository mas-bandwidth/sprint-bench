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

## Gate for publishing receipt changes

On the trusted, pinned scoring checkout with its matching panel and private case ledgers, generate the approval manifest from the selected writer outputs and their private raw archives. Keep it outside the proposed release. Select the cards and receipt names from the release plan. For multiple cards, combine the manifests only after every invocation succeeds. An example for one selection follows.

```sh
python3 -B perfection/prove.py --card c2/ranged-integers \
  --out "$writer_outputs" --private-out "$private_archive" \
  --check-public base-red reference-green > "$private_manifest"
```

Prepare the proposed publication locally. From the trusted gate checkout run the following before uploading any object, using the full commit ID of the agreed publication basis and the full object ID of the local candidate.

```sh
python3 -B perfection/check_release_tree.py --repo "$release_repo" \
  --basis "$basis_commit" --candidate "$candidate_oid" --manifest "$private_manifest"
```

The command reads local Git objects, checks every change under `perfection/receipts/` and prints the approved basis, candidate and tree IDs on success. Each selected path must have changed and must be a regular `100644` blob with the approved SHA-256. Unchanged historical receipts can stay in place. Deletions, other receipt-subtree edits and missing selections fail the gate. For a commit, its sole parent must be the basis. A standalone tree approval covers only that tree. Check the final publication commit and its parent before updating a ref.

Publish the exact approved commit onto the still-current basis. A GitHub Contents or Git Data API caller that reconstructs files, uploads a blob before this check, or advances a ref to a different commit bypasses this local gate. Such callers must check their prepared objects locally before the first upload, restrict uploads to those objects, and bind the final ref update to the approved commit and basis. Files outside the receipt subtree and commit messages require their usual release review.

## Public tree guard

`python3 perfection/public_tree_guard.py` (run by `.github/workflows/public-tree-guard.yml` on every push and
pull request) refuses any tracked file that carries case-ledger rows with expected replies, other than the
declared public ledgers listed by path and SHA-256 in `perfection/public-ledgers.sha256`; any archive; and any
receipt under `perfection/receipts/` holding a field outside the public allowlist (raw output, expected values,
or a host other than a neutral platform label such as `linux-x86_64`). Private ledgers and raw receipts live
outside the checkout (`prove.py --private-out`, which refuses a path inside the checkout). A change to a
declared public ledger updates its line in `perfection/public-ledgers.sha256` in the same commit.
