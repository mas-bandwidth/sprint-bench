# table blobs (gdscript, kotlin, odin, scala): revision 2, shared ledger repair

## Root cause

Four rows of `scoring/cases/t05-table-blobs.jsonl` disagreed with themselves.
The decode rows expected a Catalog named `sample-fresh` and `sample-empty`,
while their input bytes carried other 12-byte names; the encode rows took
`sample-fresh` and `sample-empty` as input and expected those same other bytes.
A correct implementation reads the name the bytes hold and writes the name it
is given, so it failed all four rows in every language that uses this ledger.

## The fix

The four rows keep their JSON values and now carry the Form-1 bytes of those
values: the schema compiler's own table wire (`schema pack` and `schema
unpack` over `tables/blobs/Assets.schema`) produces and re-reads each of them,
and reproduces the other four rows of this ledger unchanged. Only the name
bytes and the trailer that covers them differ. The four t05 cards raise their
revision to 2; no brief text changed.
