# gdscript/strings-and-bytes (p06-strings-bytes): revision 1 -> 2

## Root cause

- **The suite fixed one capacity.** Every scored request used `max` 8, where the length prefix is
  four bits and its alignment fills the rest of one byte. A runtime surface that read the prefix
  as a whole octet, never looked at the alignment bits and never formed a ranged length answered
  all twelve scored cases. Nothing crossed a prefix byte boundary, nothing separated a set
  alignment bit from a length past N, and no packet was cut short or followed by a byte.
- **The referee never reached the Carrier.** The brief asks for two things, the codegen hook
  (`slotP06StringsBytes`) and the runtime; the driver called only `surface("trial_observe")` in the
  runtime file, so a submission whose Carrier still answered `unimplemented` was green at the referee.
- **The brief named work the slot cannot do and left the refusal classes undefined.** The bulk
  `[N]uint8` line belongs to the array slot (its construct keys route to p07-packet-arrays at BASE).
  The tail rule has no meaning for a GDScript value that holds only its used bytes, and the brief
  did not say how the member is stored. `wire` was a class with no definition, `bits` had none,
  and the round-trip line pointed at `examples/Wire.schema`, most of whose types need other slots.

## The fix

- **Own ledger** `scoring/cases/gdscript/p06-strings-bytes.jsonl` (71 rows, 64 scored; the shared
  rows kept unchanged, 52 added). Added: length prefixes of 5, 8, 9, 11, 16 and 17 bits, in both
  directions, with a length at N and at N + 1 across the prefix byte boundary; a set alignment bit
  in the first and in the second prefix byte (`wire`), and beside a length past N
  (`length_out_of_range`, the length being read first); packets that end inside the prefix, end
  inside the payload, or carry one more byte; empty payloads under a two-byte prefix; `bytes`
  payloads that break both text rules; UTF-8 Table 3-7 refusals each beside its nearest accept
  (overlong two-, three- and four-byte forms, above U+10FFFF, 0xFE, 0xFF, a cut sequence), and the
  0x00 rule ahead of the UTF-8 rule.
- **A `roundtrip` observation of the Carrier** (`scoring/tools/trial_gd.py`, this slot only): the
  driver builds the compiler from the submission, generates GDScript for a one-field type
  (`string(N)` or `bytes(N)` from the request), reads the packet with the generated `ReadHolder`
  and writes the value back with the generated `WriteHolder`. It never touches the member, so the
  member's GDScript type stays the submission's choice. Eleven scored rows use it.
- **Brief**: the array line is replaced by the slot's real scope; the tail line by the storage
  rule that holds for GDScript; the round-trip line says the two types are isolated in a unit of
  the solver's own; the trial contract defines `bits`, each refusal class, the one ordering the
  suite relies on (length before alignment bits) and the `roundtrip` observation.

Every expected value was derived twice and the two agree: once from
`docs/PACKET-WIRE-ALGORITHM.md` at BASE (§1.2, §1.3, §2.1, §2.4, §3, §3.2, §3.3, §3.6, with Unicode
Table 3-7 written out row by row), and once from the serialize reference runtime at the head of
the schema repository (`third_party/serialize.py/src`, `serialize_string` with buffer N + 1 and
`serialize_int` + `serialize_bytes`, as SPEC.md §4.3 maps the two constructs). No row has an
encode payload that breaks both the length and a content rule, since the order of those two
writer contracts is not pinned.

## What this voids

Every result recorded for `gdscript/strings-and-bytes` on revision 1. A revision-1 pass does not
show a ranged prefix, an alignment check or a working Carrier; a revision-1 fail was judged on a
brief that left `wire` undefined.

## Proof

Receipts: `perfection/receipts/gdscript/strings-and-bytes/`. The unmodified BASE is red (gate
fail; referee red, the Carrier rows exit nonzero because the generator refuses the construct). A
reference written from this brief and BASE is green at gate and referee on all 71 rows. Mutants of
it are red at the referee on new rows: a one-octet length prefix (case-0012 onward: prefixes past
one byte, the alignment bit beside a length past N, a cut prefix); a Carrier that reads `string` as
`bytes` while the runtime surface stays right (case-0059, case-0060: the `roundtrip` rows); and the
two content refusals swapped (`mutants-new-rows.json`).

## Revision 3

The earlier generated-carrier cases always started with a new holder and stopped when a read refused. They could accept a reader that cleared a populated member on refusal. The revised adapter initializes a holder with a valid packet, calls the generated reader a second time, then serializes that same holder. The parent checks the reported read result, bytes and bit count. This exercises both field kinds and allows the implementation to choose its storage. The updated brief pins the private ledger required for this revision. Earlier grades apply to revision 2 only.

## Revision 4

The public witness takes the Chat and Block bounds from the pinned example declarations and uses their integer values in an isolated two-type unit. The pinned generator requires a separate slot to emit named constants. The referee cases carry over from revision 3.

## Revision 5

The generated-unit adapter accepts the full decimal range of bounds allowed by BASE for each field kind. The private suite checks valid and refused reads using small payloads with ten-digit bounds.
