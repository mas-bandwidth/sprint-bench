## cpp2/table-scalars, revision 2

**Root cause.** The referee scored this card on the slot-wide ledger of three cases: one
accepted value in both directions (alpha, gamma and delta set, beta at its default) and that same
image with its last byte removed. The brief asks for much more: default elision per field, both
public examples, the inclusive bounds, §4's range checks, and six named kinds of frame damage. A
solution that never elided a single field on its own, never checked a range, or refused only a
short file passed. The brief also said "follow §4's range checks" without naming the reply, and
the specification at BASE names two different refusals for the two directions, so three
different tokens were defensible for one request.

**Fix.**

- The card has its own ledger, `scoring/cases/cpp2/t01-table-scalars.jsonl` (49 cases). The
  first three are the slot-wide rows, unchanged and in the same order. The 46 new cases add: the
  two public examples of the brief in both directions; each of the four fields alone in both
  directions (the reference number of a field is not fixed); two-field and four-field values;
  every field at zero (three written, gamma elided) and at −1; both inclusive endpoints of all
  four ranges; an image whose body order is delta then alpha; an image that stores beta at its
  default; five write refusals for a value one step outside a bound; four read refusals for a
  sound frame holding such a value; and thirteen damaged frames (no bytes, no terminator on a default body and on a two-field body, a
  repeated reference, one ID in two entries, an entry no reference names, a reference above the
  count, entries out of first-use order, a non-minimal reference, a non-minimal terminator, a
  payload one byte short, a count one below, a value cut at the end of the body).
- The brief gains one paragraph after the wire paragraph. It names the two range refusals as
  `docs/SPEC-TABLES.md` at BASE does (`invalid_value` on a write, §22.2; `out_of_range` on a
  read, §4), states that a reader resolves a field by the ID its reference names and so accepts
  any body order and a field stored at its default (§3), names first-use order, a count that
  does not fit and an image under nine bytes as `wire_damaged` (§3), and puts unknown IDs, other
  kinds and kind widening outside the card.
- Front matter: `revision: 2`, `cases_sha256` of the new ledger.

**Not changed.** The driver and the line bridge: the driver passes the whole token request to
`cpp2rt::t01_run` and copies its reply, which is the surface the brief defines.

**Voids.** Every result for cpp2/table-scalars on revision 1 (brief
`e7707d227ab0ce141a3979f84ea5be464ea4ffc998ea63a2facb747df598e011`, cases
`2487ffd7c491d240a3120be53ce5c169877a1e2a7c9ca22005a7e0d35fb730c4`).

**Proof.** Every expected value was derived independently: by a reader and writer written for
this fix from `docs/SPEC-TABLES.md` §§3–5 and 22 and `tables/t01pilot/Pilot.schema` at BASE; by
the flat-table control reader and writer (it agrees on all 40 value and damage cases and on the
refusal of the nine range cases, whose two tokens the specification names); and by a reference
implementation scored green on all 49 cases through `./run.sh`. Receipts in
`perfection/receipts/cpp2/table-scalars/`: the unmodified BASE is fail (gate fail, referee red),
the reference is pass, and a mutant of the reference is fail with a named case. Two further
mutants pass the reference's own public gate and all three slot-wide cases and are red only on
new cases: the reference without its read-side range check, first at `case-0032`, and the
reference answering a write-side range violation with `wire_damaged`, first at `case-0027`.
