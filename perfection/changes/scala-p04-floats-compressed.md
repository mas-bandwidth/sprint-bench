# scala/floats-and-compressed-floats: revision 2

## Root cause

The brief asks for binary32 compressed scalars quantized with the float32 step
count of `ir.CompressedFloatParams`, exact endpoint encodings, and the shared
writer cases for NaN and off-range values. The trial transport did not observe
any of that:

- `compressed_float` requests exchanged caller-chosen step indices (`encode`
  took an integer, `decode` returned one). No request carried a real value, so
  the quantization of PACKET-WIRE-ALGORITHM §2.5, the reconstruction of §3.4
  and the writer's value check were never exercised. Writing a given integer in
  seven bits was enough to pass.
- The unit held one compressed declaration, `[0, 10]` at `0.1`, whose float32
  step count and float64 projection are both 100. A solution that sized the
  wire from `Field.Steps` instead of `ir.CompressedFloatParams` was
  indistinguishable from a correct one.
- The shared ledger scored four compressed rows, all on that declaration.
- The brief pointed at a packet-end README that the pinned tree does not have.
  The three-bit schema it meant is `test/packet-end/PacketEnd.schema`.
- The brief named the shared writer cases without saying which mechanism the
  Scala writer uses for them, while the trial needs a refusal reply.

## The fix

- Brief: the `compressed_float` transport now carries real binary32 values.
  `encode` takes the raw bits of a value and returns the packet; NaN and the
  infinities are `non_finite_float`, a finite value outside `[min, max]` is
  `out_of_range`. `decode` returns the step index, the raw bits of the
  reconstructed value and the bit width; a step above the count is
  `compressed_above_steps`, a damaged packet end is `wire`. The plain float
  bullet names a trailing byte instead of padding a 32- or 64-bit field cannot
  have. The packet-end sentence cites the schema file that exists. The refusal
  sentence says the Scala writer refuses in every build.
- Unit (Scala only, `scoring/tools/trial_jvm.py`): a second declaration,
  `Offset`, `[-0.5, 6.4]` at `0.3`. Its float32 step count is 23 and its
  float64 projection is 24; its top step reconstructs `max` exactly and steps
  24 to 31 fit the five wire bits, so every refusal stays reachable. The
  Kotlin unit is unchanged.
- Cases: the card has its own ledger, kept with the private referee and pinned by the card's
  `cases_sha256`,
  60 rows: the shared float32 and float64 rows that were right, more float
  boundaries (largest finite, signalling NaN, negative infinity, subnormals,
  truncated and over-long packets), and for each compressed declaration both
  endpoints, interior steps, values on either side of a rounding boundary,
  negative zero, every refusal of the writer cases, the first value past each
  end of the range, steps above the count, nonzero padding, an empty packet and
  a trailing byte.

Every expected reply was derived twice and the two agree on all 60 rows: once
by a script that follows the pinned algorithm with correctly rounded float32
operations, and once by the packet codecs the Go generator at the head of the
schema repository emits for the same unit.

## What this voids

Every result recorded for `scala/floats-and-compressed-floats` at revision 1.
Results of every other card are untouched: no shared ledger changed, and the
unit change applies to this card only. The scoring digest changes with
`scoring/tools/trial_jvm.py`.

## Proof

Through the scorer: BASE is fail (gate fail, referee red); a reference implementation is pass
on every case; mutants of it are fail with a named case among the new rows (a swapped refusal, an
encoder that clamps off-range values, a wire sized from `Field.Steps`, a decode that omits the
reconstructed value). The receipts are kept with the private referee.

# scala/floats-and-compressed-floats: revision 3

## Root cause

The revision-2 case ledger was published by mistake, so its cases no longer test anything a
solver could not have read. With two compressed declarations whose endpoint and step-count
packets are single bytes, several boundary cases had only one possible request each.

## The fix

- Unit: the trial unit gains a third compressed declaration, `type Span { value float32 |
  min = -3, max = 12.6, resolution = 0.02 }`, whose packet spans two bytes and whose float32
  step count also differs from its binary64 projection. The brief names it beside `Compressed`
  and `Offset`; `scoring/tools/trial_jvm.py` adds it to the Scala unit.
- Cases: a fresh ledger of 93 cases, kept with the private referee and pinned by the card's
  `cases_sha256`. It covers every class of the revision-2 ledger (float32 and float64 values
  and refusals, each compressed declaration's endpoints, interior steps, rounding boundaries,
  every writer refusal, steps above the count, nonzero padding, truncated and over-long
  packets) with new values, and shares no request with the revision-2 ledger or with any other
  ledger of this slot.

## What this voids

Every result recorded for `scala/floats-and-compressed-floats` at revision 2: the brief, the
unit and the cases changed. The scoring digest changes with `scoring/tools/trial_jvm.py`.

## Proof

Every expected reply was derived twice and the two agree on every row: a script that follows the
pinned algorithm with correctly rounded float32 operations, and the packet codecs the Go
generator at the head of the schema repository emits for the same three-declaration unit.
Through the scorer: BASE is fail; a reference implementation is pass on every case; the earlier
hand mutants (a swapped refusal, an encoder that clamps, a wire sized from `Field.Steps`, a
decode that omits the reconstructed value) are fail with a named case. The receipts are kept
with the private referee.
