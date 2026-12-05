## zig/floats-and-compressed-floats: revision 2

**Root cause.**

- The brief asked the hook `emitFloatsCompressed(u *ir.Unit) error` to "emit this construct"
  without naming any output. The hook returns only an error, so no emitted output could be
  observed, and the referee compiled only the runtime file.
- The brief wrote the step count as `ceil(clamp((max-min)/res, 1, 4294967040))` without saying
  that every operand and every result is rounded to float32, which `ir.CompressedFloatParams` at
  BASE and docs/SPEC.md §4.3 (`serialize_compressed_float`'s exact formulas) require. The trial
  passed one compressed triple, `0, 10, 0.1`, whose ratio is whole in either precision, so a
  binary64 or round-to-nearest step count passed every case.
- The `wire` refusal did not say that a trailing whole byte is wrong length.

**The fix.**

- Brief: the float32 fold is spelled out operand by operand, with two worked consequences (a
  ratio that is not whole rounds up; a bound narrows to float32 first), and the runtime clamp is
  stated against §4.6's compile-time refusal. The trial says it passes other finite triples in the
  same form; the packet length is exactly `ceil(bits/8)` bytes.
- Emitter: the brief names `func EmitP04Floats(u *ir.Unit) (string, error)` and the exact Zig
  declarations it returns: per packet type, per compressed float field, `steps` and `bits`. The
  hook returns its error.
- Driver (`scoring/zig/p04/`, entry in `scoring/tools/trial_native.py`): the trial still builds the
  runtime slot as before. It also compiles a small Go program inside the submitted checkout that
  loads a unit with the checkout's compiler and prints what `EmitP04Floats` returns. It runs that
  program on two units of its own (`Probe.schema`, `Shape.schema`: compressed fields beside bare
  floats and integers, ratios that are whole, fractional, below one, and a bound that narrows),
  compiles both outputs with Zig and answers `describe` requests from the constants. Requests of
  every other op go to the runtime slot unchanged. `scoring/test_trial_native.py` holds the recipe.
- Ledger: the card has its own, `scoring/cases/zig/p04-floats-compressed.jsonl`: the 20 shared rows
  unchanged, then 29 compressed rows over ten more triples (15 and 11 bits; a float32 fold that
  gives 31 steps where binary64 gives 30; a fractional ratio that needs a third bit; whole ratios
  whose next bit is padding; a bound that narrows to float32; the high and the low clamp; the
  short, long and padded packet), then ten emitter observations.

**What it voids.** Every result for zig/floats-and-compressed-floats on revision 1: the brief, the
trial and the cases all changed.

**Proof.** Every expected value was derived twice, and the two agree on every case: a float32 fold
written for this card from the brief and SPEC §4.3, and `ir.CompressedFloatParams` of the BASE tree
for each triple. Through the scorer: BASE is fail (gate fail, referee red); a reference
implementation is pass. An emitter that declares nothing is fail at case-0043, an emitter that
rounds the binary64 ratio to nearest is fail at case-0047, and a runtime that does the same is fail
at case-0020; the two emitter mutants pass the public gate. Receipts:
`perfection/receipts/zig/floats-and-compressed-floats/`.
