## kotlin/table-fixed-and-counted-arrays — revision 2

**Root cause.** The card said that no sibling slot is required, and then asked for work that needs
three of them:

- the trial built and scored `tables/stream/Stream.schema` (root `Feed`) beside
  `tables/t07pilot/Basket.schema`. `Feed` holds a union with a table arm and a pointer arm, arrays
  of pointers and shared nodes, so four of the seven shared cases, and the trial build itself,
  needed unions, pointers, the node table and the `&node` text form;
- the task named as its witnesses `testdata/conformance/tables/wire/armmin_fix_count_{0,1}.bin`,
  which are fixed-form (form byte 3) files of a table holding a union, and
  `testdata/conformance/feature-witnesses/counted-minimum-shapes`, whose arrays hold unions and
  pointers. No witness at BASE exercises the Basket unit;
- the refusal classes were listed without saying which input takes which, and the text read's
  refusal name is only a recommendation in SPEC-TABLES §16.2, so an encode refusal had no one
  right answer.

The shared ledger left three cases on the Basket unit (one decode, one encode, one refusal), all
on one value, so a table of three fixed answers passed the part of the suite that was in scope.

**The fix.**

- Brief: the scope is stated (integer scalars, one fixed `[N]T` and one counted `[Min..N]T` array,
  as `Basket.schema` declares them). The absent or out-of-scope witnesses are replaced by the
  schema and one public vector (a value, its file, and the same file with one element, refused).
  The trial contract names the Basket unit only, says what a decoded value holds (all three
  fields, birth values for absent fields, a short fixed array padded with defaults) and says when
  `count_over_bound` and `wire_damaged` apply on decode, that an unknown field is skipped on decode
  (SPEC-TABLES §4), and that encode refuses a value outside its field's domain (an array length
  outside the declared shape, an element or scalar outside its integer type) with `invalid_value`
  (§22.2).
- Driver: the Kotlin trial for this slot generates and compiles the Basket unit alone
  (`scoring/tools/trial_jvm.py`, `recipe`). Nothing else under `scoring/` changes.
- Ledger: the card has its own ledger, kept with the private referee and pinned by the card's
  `cases_sha256`: 37 cases on the Basket unit. Eight values are decoded and encoded: counts at the minimum, between
  and at the maximum, 32- and 16-bit extremes, the birth state (every field elided), a label of 0
  against its default of 1, and default elements at a count above the minimum. Four lawful files no
  canonical writer produces are decoded (fields stored at their birth values; a fixed array short
  of its extent; an unknown scalar field and an unknown array field, both skipped). Four decode refusals are counts (below the minimum, zero, above the maximum, a
  fixed array above its extent) in otherwise well-formed files, six are damage (a truncated file,
  a count its body cannot cover, a fixed array one element short of its count, a length past the
  body, a byte after the root terminator, a non-minimal count) and seven are encode inputs refused
  `invalid_value`: four whose array length is outside the declared shape and three with an element
  or the scalar outside its integer type. The shared ledger is unchanged.

**What it voids.** Every result for kotlin/table-fixed-and-counted-arrays on revision 1: the brief,
the trial units and the cases all changed.

**Proof.** Every expected value was derived twice and the two agree on all 37 cases: by a codec
written for this card from SPEC-TABLES at BASE (§3, §4, §16.2, §22), and by the format's reference
implementation at the head of the schema repository reading and writing the same inputs. Through
the scorer: BASE is fail (gate fail, referee red); a reference implementation is pass; mutants of
it are fail: with a named case among the added rows for a fixed array required to carry exactly
its extent, a scalar elided at zero in place of its declared default, an unknown field refused in
place of skipped, and the decode refusals swapped; at the public gate for the encode count check
removed and the encode count refusal named `count_over_bound` in place of `invalid_value`. The
receipts are kept with the private referee.

## kotlin/table-fixed-and-counted-arrays: revision 3

**Root cause.** The revision-2 case ledger was published by mistake, so its cases no longer test
anything a solver could not have read.

**The fix.** A fresh ledger of 46 cases, kept with the private referee and pinned by the card's
`cases_sha256`. It covers the same classes as before with new values, new files and a new order
(values decoded and encoded at each count bound, lawful files no canonical writer produces,
every decode refusal and every encode refusal the brief names), and shares no request with the
revision-2 ledger or with any other ledger of this slot.
The brief and the driver are unchanged.

**What it voids.** Every result for kotlin/table-fixed-and-counted-arrays on revision 2.

**Proof.** Every expected value was derived twice and the two agree: two codecs written from
SPEC-TABLES at BASE, and the format's reference implementation at the head of the schema
repository. Through the scorer:
BASE is fail; a reference implementation is pass on every case; the earlier hand mutants are
fail with a named case. The receipts are kept with the private referee.
