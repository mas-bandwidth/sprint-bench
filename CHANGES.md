# Changes to cards, the scorer and the panel

A card is never changed in place without a trace. Every change to a brief or a case ledger
raises the card's `revision` (front matter; a card without the field is revision 1), is
recorded here with the past results it voids, and changes the panel digest in `panel.json`
(`python3 scoring/panel.py check`). A fixed revision replaces the broken one: the old revision
is not kept as an alternative, and results on it are not results on the new one.

A revision that is replaced for a defect is void for every outcome, from every model and every
harness: its passes, its fails, its holds and its timeouts. A fail on a defective revision is
void even when the solution's own error was real, and a pass on it is not a pass on the fixed
card.

Results are identified by panel digest, card, revision and brief SHA-256 (the card file's bytes
after the front matter). `VOID.tsv` is the same void list in machine-readable form.

## Panel 3 — 2026-12-04

`sprint-bench-panel-3` replaces `sprint-bench-panel-2`
(digest `7cba4fe3902fe6b96e10e8d86c9af9f3a93d17122718b8a6639348e3cd5b5c0b`). The new digest is
in `panel.json`. No card, brief or ledger changed: every card keeps its revision.

### Scala table-scalars revision 2

Revision 1 compiled only the original Pilot declaration. A generator with Pilot's field order, kind tags and defaults embedded in its runtime could answer all three observations. Revision 2 compiles a second declaration with the same package, root and field names, then asks both artifacts to use the same transport. The new examples check scalar widths, signedness, declaration order and elision. The other language editions retain their prior units and ledger. All outcomes on Scala table-scalars revision 1 refer to that superseded revision.

### Scorer: a case with no record, or with more than one, is a hold and not a red

Root cause. The referee read "stdout is not exactly one line" as a wrong answer. A case that
exited 0 having printed nothing, and a case that printed two complete replies, were both red
with the case named, in two places: the parent's reader (`tools/compare_cases.py`, used by
`score.py` and the judge) for the slots whose driver prints JSON, and the trusted line bridge
(`tools/line_bridge.py`, which ended 1) for the bridged packet and table slots. Neither is a
completed wrong value: no single answer was given, so nothing was compared.

Fix, the same contract in both places:

- **No record** (stdout empty or only blank lines, exit 0): `hold`, `REFEREE_HOLD=missing-output:
  case-NNNN printed no record`.
- **More than one complete record** (two or more lines that are each a whole reply, exit 0):
  `hold`, `REFEREE_HOLD=duplicate-result: case-NNNN printed more than one record`.
- **One completed reply that is wrong or malformed** stays `red` with the case named: a wrong
  value, a reply that is not valid JSON or not a valid token line, a reply with a forged line or
  a blank line beside it, a reply with no final newline. A nonzero exit and a build failure stay
  red as before.
- Hold beats red: a submission with one wrong case and one silent case is held.
- Behind the bridge the driver's own exit status never reaches the scorer (the bridge maps it to
  0 or 1); the bridge ends 90 or 91 only for the two states above, and `score.py` reads those
  two statuses only from a bridged launch. In a direct launch 90 and 91 are ordinary nonzero
  exits, so a submission cannot choose a hold by its exit status.
- `run_card.py` names these holds `referee: missing-output: …` / `referee: duplicate-result: …`
  (they are the submission's own output, not infrastructure); `--diagnose` prints the case.

### Scorer: fail means finished on its own and wrong; everything else holds, with its cause

- **Killed by a signal** (a build or a case; a negative status or the 128+N a shell reports):
  `hold`, `signal N: case-NNNN did not finish on its own` (`build signal N` for the build).
- **A tool or runtime that could not be started** (125, 126, 127, or an infrastructure signature
  such as a missing .NET runtime on a case's stderr): `hold`, `missing-tool …`, in the build and
  in every case.
- Behind the line bridge the same two states reach the scorer as the bridge's statuses 92
  (the driver's launcher exited 126 or 127) and 93 (the driver was killed; the bridge names the
  signal on its own last stderr line). They are read only from a bridged launch.
- **Red needs a complete suite**: every case finished on its own and at least one is wrong. A
  wrong case beside a killed case or a missing tool is a hold; beside a case that ran out of time
  it is a timeout. Hold beats timeout beats red.
- The staged judge now says green (0, with the nonce), red (1) or incomplete (5), and the parent
  reads the results itself with the same rules: red or green is said only when both agree.
- **Every red names its case** without `--diagnose`: `REFEREE_RED=case-NNNN: <kind>` (mismatch,
  exited N, expected one record, invalid response, output limit; never a value). `run.sh` and
  `bench.py` results carry it as `referee_case`.
- **Per-language case ledgers** (`scoring/cases/<language>/<slot>.jsonl`, used in place of the
  slot-wide ledger when present) and **the ledger pin**: a card whose suite was revised declares
  `cases_sha256:` in its front matter. The referee holds (`missing case ledger`, `case ledger
  digest mismatch`, `case ledger not pinned`) unless the ledger it would use is exactly that
  one, so a revised card is never graded on the old shared suite by fallback.
- **A nonzero exit with no reply is missing output**, held with the exit status kept
  (`missing-output: case-NNNN printed no record and exited N`; behind the bridge, status 94).
  A nonzero exit beside a reply stays a completed failure (red, `exited N`). Consequence, stated
  plainly: the BASE stubs of the interpreted languages (js2, lua2, python2, part of moo2 and
  gdscript) raise and print nothing, so BASE there is gate fail + referee hold = `hold`, not
  `fail`; for the compiled languages BASE does not build against the driver and stays red.
- **A build error is red with cause `build-error`**, and the compiler's output is kept.
- **Both witnesses in the final JSON**: `gate`, `gate_cause`, `referee`, `referee_case`,
  `referee_cause`, `referee_diagnostic` (exit statuses, compiler lines and the candidate's own
  stderr for cases that did not come out ok), whatever the verdict. `REFEREE_TIMEOUT` names
  its case. **Combine**: a hold on either side beats everything; a timeout on either side beats
  a red on the other (gate fail + referee timeout is a timeout, never a fail); a fail needs
  both sides complete.
- `referee_red_kind` classifies the trusted witness of a red (mismatch, build-error, case-exit,
  malformed-reply, output-limit); the witness is read only from the parent scorer's own stdout,
  one line exactly, never from diagnostic stderr. Counting rule: an attempt is a wrong answer
  only with the witnessed kind `mismatch`; the other red kinds are reported under their own names.
- **Identity.** A card's panel row carries `pinned_cases_sha256`, the digest its front matter
  declares ("" when none), so changing only the declared pin changes the row and the panel
  digest. A proof receipt (`perfection/prove.py`) is bound to BASE, revision, brief, ledger,
  pinned digest, scorer digest and reference digest: a receipt made under another value of any
  of them is neither reused nor counted.
- The dotnet wall fix (finding F4): an invented passwd and group entry inside the wall; the
  workload and missing-runtime messages are infrastructure signatures.

Tests: `scoring/test_judge.py` `CompleteSuiteTest` (killed, 127, timeout beside a mismatch in
both orders, a complete mismatch, a killed build, a missing runtime in a case),
`scoring/test_case_ledger.py` `LedgerPinTest`, `RecordContractTest` (direct) and `BridgedRecordContractTest`
(bridged, with the real bridge run over stand-in drivers).

Void: none by this change alone. A red recorded under panel 2 whose only failing cases printed
no record or more than one would be a hold under panel 3. None is known in the results
examined; the one recorded result of this shape, deepseek-flash on zig/fixed-form-core r1
(refusals ending in two newlines), is one reply followed by a blank line, which is a malformed
reply and red under both panels, and that revision is void already.

## Panel 2 — 2026-12-04

`sprint-bench-panel-2` replaces `sprint-bench-panel-1`
(digest `4019810fa4715c1e359e7b9f8565a28ea07da677f184bc45dbd1477287e184b5`: the tree at
8ec645f, by the same digest rule). The new digest is in `panel.json`.

### Linux isolation for submitted code

The public gate, referee build and each case now run in a fresh bubblewrap
namespace. The referee compares the captured responses in its own process
after rechecking the scoring digest. Setup failures hold the attempt. This
change updates the scorer digest and leaves the card revisions intact.

### Scorer: the Scala gate needed the network, and infrastructure trouble scored as red

Root cause. The scala cards' gate (`go test` → `runSlotNative` → `scala-cli test`) resolves
Scala 3.10.1 and MUnit 1.2.1 through coursier. The runner gave the gate no dependency cache, and
the BASE test helper gives scala-cli a fresh home per test, so every gate run of every scala
card downloaded the toolchain from Maven Central. At width, Maven Central answered HTTP 429 and
the gate exited 1 on a correct solution. The referee builds the same solution offline from
`$COURSIER_CACHE`, so it was green: gate red, referee green, on one tree. On a machine with the
network but no cache the disagreement reverses (gate green, referee red with "missing pinned
Scala dependency"). Either way the old runner called it a fail.

Fix.
- `scoring/toolchains/scala-coursier.lock` pins the 40 Scala artifacts by Maven path and
  SHA-256; `python3 scoring/toolchains.py scala fetch` fills a cache from Maven Central by
  exactly those URLs and digests, and `scala verify` checks one.
- The runner gives the agent harness, the gate and the referee the same `COURSIER_CACHE` with
  `COURSIER_MODE=offline`. No scala card touches the network while it is attempted or scored.
- Verdicts are now `pass`, `fail`, `hold` or `timeout` (`scoring/run_card.py`: `judge_gate`,
  `judge_referee`, `combine`). A verdict needs a complete run: both of the card's tests by exact
  name, each with exactly one terminal result. `fail` needs a witnessed, named failure: a
  `--- FAIL:` for one of the two tests with the other also reported (a test failure), no test
  run at all because the candidate does not compile (a build error, named apart), or a referee
  case that is wrong. Everything short of that is a `hold`, and hold beats red: a missing tool
  or pinned dependency, a download error, a gate that was killed or ended on a signal, a test
  with no result, a `--- SKIP:` (never a pass, and not a failure), two results for one name,
  results that contradict the exit status, or any nonzero exit without a named failure. A
  timeout is its own category and never a failure. A card whose toolchain is absent is held
  before any attempt is made.
- The referee's word counts only when it finished saying it: exactly one `REFEREE_VERDICT`
  line and a matching exit status (green 0, red 1, hold 2, timeout 3). A green line followed by
  a kill, two different lines, or a green line with exit 2 is a hold.
- Inside `scoring/score.py`, red is only the judge's own finished word: it exits 1 cleanly and a
  failing build or case can be shown for it. A judge that was killed or ended on a signal, that
  could not be started, that failed inside its phase, or that exited 0 without the pass line for
  this run's nonce is a hold, even when every case output on disk is the expected one.
- An agent harness command must exit 0 when it has made its attempt. Any other exit (a command
  that is not found, a crash, a kill) is a hold and nothing is scored: the untouched BASE is
  never graded as the model's work.
- Each bench result keeps three states apart: `submission` (made, or none and why, with the
  harness's exit status), `gate` and `referee`.
- `scoring/tools/install_scala_cache.py` installs the pinned cache on a host in one idempotent
  step for a fleet play: fetch by the lock, verify every SHA-256, swap in, read-only, then one
  real offline `scala-cli test` against it.
- `panel.json` is verified field by field and row by row against a fresh build before anything
  is scored (`./run.sh`, `./bench`, `scoring/score.py`) and by `scoring/panel.py check`; an
  edited row is caught even when the stored digest was left alone.
- `score.py --diagnose` now reads each reply with the judge's own reader. It used to print
  `ok` for a reply the judge refused (a second newline), so a red verdict could show no
  failing case.
- `bench.py`: `--card-timeout 0` means no limit; results carry `verdict`, `cause`, the card
  `revision` and the panel digest.

Card revisions: none (the scala briefs are unchanged; the defect was the scorer's).

Void under panel 1: exactly these four results (scored by this repository's runner at 8ec645f):

| card (r1) | model | run | recorded | on re-score with the fixed runner |
|---|---|---|---|---|
| scala/fixed-form-core | MiniMax-M4 | amd1-m4-nolimit | gate 1, referee green | pass (gate pass, referee green) |
| scala/fixed-form-core | deepseek-v4-pro | amd1-dsv4pro-nolimit | gate 1, referee green | pass |
| scala/floats-and-compressed-floats | MiniMax-M4 | amd1-m4-nolimit | gate 1, referee green | pass |
| scala/floats-and-compressed-floats | deepseek-v4-pro | amd1-dsv4pro-nolimit | gate 1, referee green | pass |

These four are the whole void set for this defect. The evidence supports no more: each was
replayed, and each re-scores as pass with the pinned offline cache. The runner did not keep
the gate's own output in those runs; the Maven failure (`Error downloading …`, `HTTP 429`) is
in the agent's own gate runs in the same session's log for three of the four, and the fourth
(deepseek-v4-pro, floats-and-compressed-floats) shows the same gate-red, referee-green split
without a 429 line in its log. No other scala result is voided: a scala fail, pass or timeout
on panel 1 stands as recorded unless its own evidence shows this failure.

Not affected: results scored by a harness that already handed the gate a pinned offline
coursier cache.

### zig/fixed-form-core: revision 2

Root cause. The referee builds its driver in a directory that holds only
`internal/codegen/zig/runtime/*.zig` and its own `main.zig`; nothing the card's Go hook
generates exists there, so the runtime file must carry the `Cfg` layout itself. The r1 brief
said only that the referee "compiles `main.zig`". A solution that emitted the layout from the
generator and imported it from the runtime (the design the brief's first hook invites) passed
its gate and failed the referee's build with `unable to load "fixed_form_core.zig"`. The r1
brief also said "one JSON response line" where the referee enforces exactly one line ending in
exactly one newline; a solution printing a second newline on refusals was red while
`--diagnose` reported every case `ok`.

Fix. r2 adds two sentences to the trial driver contract: what the referee's build directory
holds (and so what the runtime file may import and must carry), and the stdout framing as the
referee reads it (one JSON value, then a single newline as the last byte; a second newline
anywhere fails the case).
Nothing else in the brief, the BASE, the gate or the ledger changed.

Proof of r2. BASE stub: gate fail, referee red. A reference written from the r2 brief and the
BASE tree alone (a separate solver that saw no cases and no other solution): gate pass, referee
green at first scoring; after the stdout sentence was reworded in review to match the judge's
reader, a second such reference from the final text (brief SHA-256
`ea346fd108b04ac3d15e35821dc63f3505b4b195fa13805ce97d9954a2e262b3`): gate pass, referee green
again. The recorded r1 solution that passed still passes; the two r1 reds re-score as
fail with the cause named, and both causes are now stated in the brief.

Still open on this card (found by the reference solve; none touches a scored case, so r2
stands, and they are the work list for a revision 3): the brief tells the test to run
`internal/fixedvector` vectors, but that package does not build at BASE (it imports
`internal/slowtest`, absent from the tree) and its vector files are build output that is not
committed; "SPEC-TABLES §18" is cited for decode invariants that live in §3.4 and §6.5 and in
FIXED-FORM-ALGORITHM §4–§5; the contract names three refusal classes without saying which of
the spec's other classes map to `wire_damaged`, or what an encode refusal is called; and
`runtime/root.zig` carries a BASE test that expects every slot to stay unimplemented.

Void: revision 1 (brief SHA-256 `512ee1d8d7c8e1f0782da403a758769ed728843d588d6045019237e2c7a660d4`)
for every outcome, from every model. The results recorded on it in the runs examined:

| model | run | recorded | note |
|---|---|---|---|
| deepseek-v4-pro | amd1-dsv4pro-nolimit | gate green, referee red | the defect itself: the runtime imports a generated file |
| deepseek-flash | amd1-dsflash-900s | gate green, referee red | the defect itself: all four replies correct, refusals end in two newlines |
| deepseek-flash | amd1-dsflash-diag | pass | void with the revision; it is not a revision 2 pass |
| MiniMax-M4, deepseek-flash, deepseek-v4-pro | four timed-out or stopped runs | timeout | void with the revision |

### PATHS named files that do not exist at BASE: 17 cards, revision 2

Root cause. The `PATHS` line of these cards named the slot's runtime file with another
language's extension (`.py` or `.java` for a `.cs`, `.java` or `.mjs` file). The body of each
brief names the real file. An agent that reads the tree is unaffected; the stock harness
(`bench-harness v1`) writes exactly the files `PATHS` names, so it wrote the solution to a
file nothing compiles. Found by `scoring/lint_cards.py`, which now checks every card.

Fix. The one path in each `PATHS` line, nothing else:
csharp2 128-bit-integers-and-fixed-point, constants-enums-and-flags, packet-arrays,
packet-structs-and-unions, table-scalars, table-strings-and-bytes; java2
128-bit-integers-and-fixed-point, packet-arrays, packet-structs-and-unions, table-scalars,
table-strings-and-bytes; js2 128-bit-integers-and-fixed-point, constants-enums-and-flags,
packet-arrays, packet-structs-and-unions, table-scalars, table-strings-and-bytes.

Void: revision 1 of each of these 17 cards for every outcome, from every model and every
harness. A stock-harness attempt wrote its solution to a file nothing compiles; an agent that
reads the tree was not misled, but the revision it ran is defective and is replaced, so its
results do not carry over. `VOID.tsv` lists the 19 results recorded on them in the runs
examined (16 passes, 2 timeouts, 1 fail), among them all results on js2, csharp2 and java2
128-bit integers and on csharp2 and js2 constants, enums and flags.

### The 128-bit integer reds: real solution errors

The 128-bit integer card was suspected because it went gate green, referee red and then passed
on a re-run. Each red was replayed and is a real error against an explicit line of the brief;
the gate is the solver's own test, so it cannot catch a solver's misreading of the contract.
No brief or ledger change came out of this.

| card | model | run | what the solution got wrong | standing |
|---|---|---|---|---|
| rust2/128-bit-integers-and-fixed-point r1 | deepseek-v4-pro | amd1-dsv4pro-900s | declares `Reason::NonZeroPadding`; the brief gives `NonzeroPadding` and says the driver matches the five variants exactly | the red stands |
| lobster2/128-bit-integers-and-fixed-point r1 | deepseek-v4-pro | amd1-dsv4pro-900s | accepts a `uint128` write of a negative value and of a value above `2^128 - 1`; the brief says both refuse as `invalid_value` | the red stands |
| js2/128-bit-integers-and-fixed-point r1 | deepseek-flash | amd1-dsflash-900s | reads the token line as `LAYOUT OP ...`; the brief gives `encode uint128 VALUE` | **void**: revision 1 of this card is void for every outcome (its `PATHS` line, above). The error was real; the result does not count |

### Leads examined, not card defects (left unchanged)

| card (r1) | model | run | finding |
|---|---|---|---|
| scala/integer-bits | deepseek-v4-pro | amd1-dsv4pro-900s | Every case exits 1: the solution's hand-written JSON reader has no array case and the request's `params` holds one. The brief promises "one UTF-8 JSON request line" and shows `"params":...`; a reader of JSON must read JSON. Two other models pass from the same brief. The red stands. A later revision could show the `params` shape. |
| gdscript/strings-and-bytes | deepseek-v4-pro | amd1-dsv4pro-900s | 16 of 19 cases wrong, starting with the decode of `hello`; the brief states the request and reply shapes these cases use, and two other models pass from it. No brief or gate fault was found. The red stands. |
| lua2/ranged-integers | — | — | Proven in the ledger, two recorded passes, no gap on record for the current text. Unchanged. |

### C++ integer bits, revision 2

The referee can now pass explicit output capacity, inspect the native status and compare the returned bit count on encode and decode. The supplemental C++ ledger is private. Results on revision 1 describe its original, narrower six observations.
## Lua scalar table r2

The referee checks standalone and assembled exports, every field-elision pattern, and malformed directory entries. Grades of lua2/table-scalars r1 belong to the previous revision.

## Lua scalar table r3

The brief now specifies integer widening within Pilot's four fields and named form-byte refusals before trailer validation. Re-prove r2 results against the expanded revision.
### C# integer bits, revision 2

The native referee now observes exact packet-end status codes, decoded bit counts and encoded lengths across independent field layouts. Revision 1 outcomes measure the earlier, coarser checks and do not qualify the revision 2 card.
## Go integer bits, revision 2

The previous six cases used one packet layout and merged three distinct end-of-packet refusal names. Revision 2 tests other layouts, exact refusal names and the rendered template helpers. It specifies the helper signatures so a fresh implementation has the same call contract as the grader. All outcomes on Go integer-bits revision 1 are superseded.

Go integer bits revision 3 corrects the explanation of a negative signed value and of partial progress during a failed wide-field read. The callable interfaces and observations are identical to revision 2. Receipts continue to identify their original brief revision.

## GDScript floating-point fields, revision 3

The external referee now reads the floating value from a generated packet and measures the bytes and bit count on write. Revision 2 added those observations. Revision 3 also checks the quantization clamp at the upper endpoint. All outcomes on revisions 1 and 2 of this card are superseded for every model. The card pins the required private ledger.
