# odin/ranged-integers (p03-ranged-int): revision 1 -> 2

## Root cause

The brief asks for four procedures and several behaviours that the referee never reached:

- `read_ranged` and `write_ranged` (one field at the cursor) were never called. The driver called only
  `decode_p03` and `encode_p03`, each one field at bit 0 of its own packet, so a runtime whose cursor
  procedures were absent in all but name, or right only at bit 0, scored green.
- `encode_p03` must refuse an `out` that is too small. The driver always passed 64 bytes.
- A singleton range (`min == max`, zero bits) was in the shared ledger only as an unscored smoke row; no
  scored case had one, on either side.
- A read on a failed stream must refuse even when it needs zero bits. Nothing asked.
- The scored refusals were one encode above the range and one decode above the span: no value below the
  range, no truncated packet, no trailing byte, no nonzero padding, no span above 2^31 or of 64 bits.

The brief also cited `docs/PACKET-WIRE-ALGORITHM.md` §6 for the packet end. At the card's BASE §6 is the
oracle fixture list; the packet end (`END`) is defined in §3.

## The fix

- `scoring/odin/driver.odin` (the driver of this slot and language only). Two additions, both selected by
  the case's `params`; a request without them runs exactly as before.
  - `cap`: `encode_p03` is given an `out` of exactly that many bytes.
  - `lead_min`, `lead_max`: the packet holds two fields. Decode makes a `Read_Stream`, calls `read_ranged`
    for the lead and for the field, then `stream_end`, and prints both values and `bits_read`. When the
    lead read refuses, the driver sets `failed` and still makes the second call; a second read that
    accepts is printed as its own reason, which no expectation matches. Encode calls `write_ranged`
    twice on a `Write_Stream`, flushes, and prints the bytes and `bits_written`; a refused write that
    moved `bits_written` is printed as its own reason. A refusal in this form is printed by the name the
    procedure returned, so a read that answers `.Range` or a write that answers `.Wire` is not the
    expected reply.
- `scoring/cases/odin/p03-ranged-int.jsonl`: the card's own ledger, 48 scored rows, replacing the shared
  14-row file (10 scored) for this card only. Whole-packet decode and encode: both ends of a range, a
  shifted negative range, a range crossing zero with a 33-bit span, a span of exactly 2^32, the full
  64-bit span, a span of 2^63 with an all-ones offset, singletons (accept, a non-empty packet, a value
  outside), the first offset above a span, a truncated packet, a trailing byte, nonzero padding,
  values below and above the range, and `out` at exactly `length`, one byte short, and empty for a
  singleton. Two-field packets: a field at bit 2, 3, 8 and 10, a 64-bit field at bit 3, a zero-bit
  lead, a zero-bit field after a lead, a lead above its span followed by a zero-bit read, a field
  above its span, a truncated field, nonzero padding, and a write refused for the lead and for the
  field.
- The brief: the spec citation is corrected, "too small" is stated as `len(out) < length`, and the
  driver contract describes the capacity and the two-field form.

## What this voids

Every result for odin/ranged-integers on revision 1. A revision 1 pass does not show that the cursor
procedures, the short-`out` refusal or the singleton work; a revision 1 fail was judged on a suite that
is no longer the card's.

## Proof

Through `./run.sh --diagnose odin/ranged-integers <solution>` on this revision (receipts in
`perfection/receipts/odin/ranged-integers/`):

- BASE (an empty solution): fail; gate fail, referee red.
- A reference written from the brief and BASE: pass; gate pass, referee green on all 48 cases. Every
  expected value was also computed independently from the spec's pseudocode, and the two agree on every row.
- The mechanical mutant (a flipped comparison in `read_ranged`): fail, referee red, case-0009 (the scored
  singleton decode, a row revision 1 did not have).
- Four hand-made mutants of the reference, each a fail with a named case on a new row:
  - cursor procedures right only at bit 0: case-0033 (and every two-field accept row);
  - `encode_p03` never refuses a short `out`: case-0032;
  - a zero-bit read that ignores a failed stream: case-0038;
  - `read_ranged` answering `.Range` for an offset above the span: case-0038 and case-0039.
- Controls: a gate with a missing terminal result and a gate with a duplicated one both hold. The two
  reply controls (silent exit, reply written twice) are inert on this card and scored pass: they hook
  `run_p03`, which this slot's driver never calls. The reply is printed by the driver, outside the
  submission, so a submission cannot leave it out or double it.
