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

## Next pin freeze: one line bridge, neutral receipts, public tree guard

Scorer change; no card revision and no ledger change, so no result is voided by it. `tools/line_bridge.py`
now carries every card-scoped transport that card revisions had added on their own branches (Go P07
template surface and native refusal names, JavaScript P04 `compressed_probe` and native refusal names,
C++ P02 `initial_buffer`, Lobster T01 full vector and T04 returned bits, Rust T01 slot marker and decode
bits, Rust T04 `--observe-bits`, Goose T04 module load, Python P08 reserved union tag). Each is selected
only by a field its own ledger rows carry; every row of every public ledger translates exactly as before.
A P04 encode reply's bit count is passed on as the integer the driver reported, so a wrong width is a
compared value rather than a malformed reply. Proof receipts name a neutral platform label, never a
machine, and hold only status, failure kind, case IDs and digests; `perfection/public_tree_guard.py`
refuses private ledgers, archives and unsafe receipts in the tree.

## Reviewed card development integration

Rust packet arrays advances to revision 5, C table strings and bytes to revision 4, and Go fixed atan2 to revision 3. The Go adapter selects the pinned ledger by digest and checks the input domain of revised atan2 fixtures.

## P05 replacement ledger development stage

C, C++, C#, Go, Goose, Java, JavaScript, Lobster, Lua, Moo, Python and Rust adopt the intervening P05 contract clarifications and then the replacement ledger revision. Python also identifies the submitted module entry point directly.

## Panel 4 — 2026-12-05

`sprint-bench-panel-4` replaces `sprint-bench-panel-3`
(digest `fe35f7243c5f4391a763798b6c1c5ebbb84d6b52bf57e7c15a39a0a26d40a246`). The new digest is
in `panel.json`. The scorer digest changes, so every receipt and result recorded under panel 3
is a result under panel 3 only: proofs are made again under panel 4.

### Scorer: the line bridge carries the driver's true exit status

Root cause. `tools/line_bridge.py` collapsed three different endings into its own exit 1, which
the scorer read as `exited 1` (kind `case-exit`): a driver executable that was missing or not
executable (Python's `FileNotFoundError` or `PermissionError` escaped as a traceback), one
malformed reply from a driver that exited 0, and a reply followed by the driver's own nonzero
exit (exit 7 was reported as exit 1). A reply that was not ASCII also escaped as a traceback.

Fix. The bridge now ends with a status for each state and names the driver's true exit status
on its own last stderr line, written after the driver has gone; `tools/compare_cases.py` reads
the statuses only from a bridged launch:

| bridge status | driver | outcome |
|---|---|---|
| 0 | exited 0, one well-formed reply | compared |
| 90 / 91 | exited 0, no record / more than one | hold `missing-output` / `duplicate-result` |
| 92 | could not be started (missing or not executable, or its launcher exited 126 or 127) | hold `missing-tool` |
| 93 | killed by a signal | hold `signal N` |
| 94 | exited N with no record | hold `missing-output`, N kept |
| 95 (new) | exited N after a reply | red `exited N` (kind `case-exit`), N the driver's own |
| 96 (new) | exited 0 with one malformed reply | red `invalid response` (kind `malformed-reply`), status 0 kept |
| 97 (new) | — (the bridge could not translate the trusted request) | hold `bridge-error` (infrastructure) |

Any other status from a bridged launch (the bridge's own crash) is a hold `bridge-error`, never
a red. `score.py --diagnose` and the `REFEREE_DIAGNOSTIC` lines show the driver's own exit status
behind the bridge, not the bridge's.

A deliberate reading of the work item. The item asked for "malformed output -> hold
malformed-output with the status kept". Under panel 3's contract, kept here, one completed reply
that is malformed is a red in a direct launch (`invalid response`, `expected one record`). A
bridged malformed reply is therefore red too, with kind `malformed-reply` and the driver's status
0 kept in the diagnostic, so bridged and direct cards read the same behaviour the same way. What
the item fixed is kept: it is no longer misreported as `case-exit` with exit 1.

Tests: `scoring/test_judge.py` `BridgedRecordContractTest` (`test_exit_fidelity_end_to_end`:
the real bridge over stand-in drivers, read by the scorer's own reader: a missing and a
non-executable driver hold `missing-tool`, a reply then exit 7 is `exited 7`, a malformed reply
is `invalid response` with status 0, a forged bridge line from the driver is not read;
`test_bridged_and_direct_launches_agree`: seven driver behaviours give the same outcome, or the
same red kind, bridged and direct; `test_a_status_the_bridge_never_gives_for_a_driver_is_the_bridge_failing`).

### Scorer: zig and odin strings-and-bytes transport (finding F5)

`scoring/controls/native06/bridge.py` raised `ValueError("native framing")` when the native
driver printed two lines, so two complete replies were a red `exited 1` instead of the
`duplicate-result` hold every other launch gives. It also dropped the driver's stdout when the
driver exited nonzero (a reply beside a nonzero exit read as missing output) and crashed on a
reply it could not read. It now passes two or more complete replies on as that many records
(the scorer holds `duplicate-result`), no line as no record (`missing-output`), the driver's own
nonzero exit with whatever it printed (red `exited N` beside a reply, a hold with no reply), and
one line it cannot read as one invalid response (red `malformed-reply`). The driver's stderr is
no longer swallowed. Tests: `scoring/test_bridges.py` `Native06BridgeTest`.

### Scorer: lobster2 bridged runner (finding F6)

The lobster2 runner filters lobster's compile warnings from stdout with `grep -v`. When every
line was a warning, `grep -v` exited 1 and the bridge read a failed case, and the runner's
`|| exit 1` replaced every lobster exit status with 1 and dropped its output. The p07 and p08
drivers always print a warning, so "no record" was red there. The runner now ends with lobster's
own exit status, never the filter's: only warnings is no record (`missing-output` hold), a reply
beside lobster's nonzero exit N is red `exited N`, and 127 or a signal reach the bridge as they
happened. Tests: `scoring/test_bridges.py` `Lobster2RunnerTest` (including the real bridge).

### Scorer: the gate's forged pass (finding F1), decided by the referee

The gate runs the card's tests from the submission's own test file (every card's `PATHS`
includes it) in the submission's process, so its result is self-attested: an empty test passes
it honestly, and its `--- PASS` lines and exit status can also be forged: both `--- PASS` lines, then `syscall.Exit(0)`
(which `go test`'s `-test.paniconexit0` does not see). No check inside that process can tell a
forged pass from a real one. This is not closed, and cannot be inside the gate; it is harmless
to the verdict because the gate never decides a pass alone: `pass` needs the referee green, and
the referee observes each case from outside the submission. A forged gate pass beside a referee
red is a `fail`, beside a hold a `hold`, beside a timeout a `timeout`. The proof
controls now state both expectations (`perfection/prove.py`): `control-duplicate-gate-forged`
on the reference is expected to pass ("the gate is not trusted; the referee decides"), and
`control-duplicate-gate-forged-mutant` must be a fail with a named mismatch; the mutant receipt is
the one that counts, and a pass there is a finding. Documented in `docs/README.md`; tests:
`scoring/test_judge.py` `ForgedGateTest`, `perfection/test_prove.py` `ForgedGateControlTest`.

### Scorer: the counting rule

Replacing panel 3's wording ("an attempt is a wrong answer only with the witnessed kind
`mismatch`"):

- A **fail** is an attempt whose code finished on its own and was red. Its kind is named:
  `mismatch`, `build-error`, `case-exit` or `malformed-reply` (the referee's witness), or
  `gate-test-failure` (the public gate's `--- FAIL` where the referee did not go red)
  (`run_card.fail_kind`, `fail_kind` in `./run.sh`'s JSON and in every bench result). Each is
  a fail of the model's attempt.
- An **imposed limit** is never a fail, like a time limit: a case reply or a build whose output
  passed the scorer's output limit is a `hold` with cause `output-limit` (it was a red of kind
  `output-limit`), beside a wrong case too; the staged judge says incomplete. The wall's capture
  limit and the submission's file-count and size limits were holds already.
- Only a witnessed **mismatch** is a card-proof witness: a reference's mutant must be red with a
  named mismatch (`perfection/README.md` item 1; `run_card.proof_witness`). The other fail
  kinds prove nothing about the card's cases.
- An attempt in which **no code was graded** (the stock harness's reply was not a file map, so
  nothing reached the scorer) is a `hold` with cause `harness-reply`, never a fail. It was a
  `fail` before.
- Holds and timeouts are never fails.

`bench.py`'s summary line and report give the fails by named kind and the number of witnessed
mismatches (`fail_kinds`, `mismatch_witnesses`). Tests: `scoring/test_judge.py`
`CountingRuleTest`, `OutputLimitTest`.

### Scorer: .NET first-use mutex in the candidate wall (csharp2)

Root cause. Every wall has a fresh home, so each dotnet process in it runs as a first use, and
concurrent first-use dotnet processes race creating the parents of the shared-memory mutex
directory (`NuGet-Migrations`, `mkdirat(.../session1) == -1; errno == ENOENT`). The same correct
csharp2 source passed the public gate in 1 of 4 fresh walls. Fix: when `DOTNET_ROOT` is set, the
wall creates `/tmp/home/.dotnet/corefx/Runtime/SharedMemory/.dotnet/shm/session1` before any
process starts. Test: `scoring/test_candidate_wall.py`
`test_dotnet_first_use_mutex_directory_exists_before_any_process`.

### Driver: goose2 constants-enums-and-flags appends to and preserves the caller's buffer

The goose2 p01 driver now calls each slot entry point twice, once with an empty output buffer and
once with a buffer holding two sentinel elements, and checks that the call appends its result
after the sentinels, leaves them intact, and appends nothing on a refusal. A completed call that
breaks that output contract replies with a refusal no case expects, so it is a red `mismatch` at
the case, never a hold. A conforming implementation's replies are unchanged.

### What panel 3 results read differently now

No result is re-labelled in place; each is a result under panel 3. Read with this pin's rules, a
panel 3 result of these shapes would come out differently:

- bridged slots: a missing or non-executable driver, or a crash of the bridge itself, was red
  `exited 1`; now a hold. A malformed reply was red `case-exit` (exit 1); now red
  `malformed-reply`. A reply followed by the driver's exit N was red `exited 1`; now red
  `exited N`.
- zig and odin strings-and-bytes: two complete replies were red; now a hold
  (`duplicate-result`). A reply beside the driver's nonzero exit was a hold; now red `exited N`.
- lobster2 bridged slots: only warnings and no reply was red; now a hold (`missing-output`). A
  reply beside lobster's nonzero exit was a hold; now red `exited N`.
- csharp2: a correct submission whose gate failed on the first-use mutex race (`NuGet-Migrations`)
  was a fail; now it passes.
- goose2 constants-enums-and-flags: an implementation that overwrote or corrupted the caller's
  buffer could be green; now it is red with a named mismatch.
- an output past the scorer's limit was red; now a hold (`output-limit`).
- a stock-harness reply that was not a file map was a fail; now a hold (`harness-reply`).

### Scorer: the generator hook is exercised (hook cases are part of the scorer)

Root cause. A card's brief promises a hook (a registered slot, a returned success, emitted code
or native exports), but the referee scored only the slot's runtime file through its driver: a
solution that left the hook as BASE's unimplemented error, or broke its registration, could be
green.

Fix: the scorer appends its own hook cases to every card with a hook contract.

- **One ordered case list** (`scoring/tools/hook_cases.py`, `case_list(lang, slot, ledger)`): the
  ledger's cases `case-0000`, `case-0001`, … in file order, then the hook cases `case-hook-0`,
  `case-hook-1`, … from the first family module that applies (`hook_rows(lang, slot)`). Plan
  and stage, the staged judge and the parent's own comparison all build this one list; the judge
  and the parent hold (`case list`) if theirs is not the planned one (`plan.json` records
  `case_list_sha256`).
- **Ledgers are never edited** and no card's revision or `cases_sha256` changes for a hook case:
  the hook rows and their expected replies are scorer code, bound by the scorer digest. The same
  rows apply with a privately installed ledger. A ledger row that names a `case-hook-` id is
  refused (a hold), never dropped or doubled; rows are never de-duplicated by op.
- **Judging is unchanged**: a completed typed reply that differs is a `mismatch` naming the
  hook case verbatim (`REFEREE_RED=case-hook-0: mismatch`); a killed process, a missing record
  or a timeout on a hook case is a hold or a timeout, and any unfinished case outranks a red.
- Every report layer keeps the id verbatim: verdict lines, `--diagnose`, the final JSON
  (`case_list`, `hook_cases`, `case_list_sha256`), and proof receipts, which bind
  `case_list_sha256` beside `cases_sha256`. A witness is recognised by membership in the card's
  schedule (`run_card.schedule`), never by the shape of its name.

Families:

- go2, java2, python2, csharp2 (`scoring/tools/hook_go_jvm_cs.py`; slots p01–p08, t01, t04):
  the briefs keep the slot's registration and require its hook to return nil. After the driver
  builds, a trusted accessor compiled into the BASE package looks the slot up in the package's
  own registry and calls its hook once (a recovered panic reports failure); `case-hook-0`
  expects `{"registered": true, "returned_success": true}`. BASE's unimplemented hook or a
  missing registration is a named mismatch on `case-hook-0`.

- c2, cpp2, rust2 (`scoring/tools/hook_native.py`; slots p01–p08, t01, t04) and odin p03: an
  observer compiled into the BASE package (a `go build -overlay` probe file and a small main
  program) calls the slot hook the brief names. c2 and cpp2: `{"registered": true,
  "returned_success": true}`. rust2, whose briefs stipulate an empty hook: also
  `"nil_files": true` (a nil error and a nil output map). odin p03 (a typed hook return):
  `{"returned_success": true, "nil_unit_refused": true}`. A panicking hook is recovered and
  observed as not returning success.
- Not yet exercised, so not in this panel: the scripting family (goose2, js2, lobster2, lua2,
  moo2 native surfaces), and the odin and zig cards whose briefs do not yet state a callable
  output API (odin t07, f03, f04; zig p04, t07). Their hook claims stay unverified by the
  scorer until a later panel.

Tests: `scoring/test_hook_cases.py` (hooks scheduled from an unmodified ledger, the same list at
plan, judge and parent, non-contiguous ids end to end, a completed false observation is a
mismatch naming `case-hook-0`, a lost process is a hold, a hook mismatch beside an unfinished
ledger case is a hold, an id outside the schedule is rejected), `scoring/test_hook_go_jvm_cs.py`, `scoring/test_hook_native.py`.

### Card revisions

Each revision below replaces the previous one for a defect; every outcome on the replaced
revision is void (passes, fails, holds and timeouts, from every model and harness). The
change note names the root cause, the new or changed rows and the receipts.

| card | revision | change |
|---|---|---|
| c2/packet-arrays | 1 → 2 | [change note](perfection/changes/c2-p07-packet-arrays.md) |
| c2/table-scalars | 3 → 5 | the C11 form byte is dispatched before its trailer |
| cpp2/128-bit-integers-and-fixed-point | 1 → 2 | [change note](perfection/changes/cpp2-p05-int128-fixed.md) |
| cpp2/packet-arrays | 1 → 2 | [change note](perfection/changes/cpp2-p07-packet-arrays.md) |
| cpp2/table-scalars | 1 → 2 | [change note](perfection/changes/cpp2-t01-table-scalars.md) |
| go2/packet-arrays | 1 → 2 | [change note](perfection/changes/go2-p07-packet-arrays.md) |
| goose2/128-bit-integers-and-fixed-point | 1 → 2 | [change note](perfection/changes/goose2-p05-int128-fixed.md) |
| goose2/constants-enums-and-flags | 1 → 2 | [change note](perfection/changes/goose2-p01-const-enum-flags-citation.md) |
| java2/table-scalars | 4 → 5 | scalar range refusals on reads and writes distinguished |
| js2/floats-and-compressed-floats | 1 → 2 | [change note](perfection/changes/js2-p04-floats-compressed.md) |
| js2/integer-bits | 1 → 2 | [change note](perfection/changes/js2-p02-int-bits.md) |
| lobster2/128-bit-integers-and-fixed-point | 1 → 2 | [change note](perfection/changes/lobster2-p05-int128-fixed.md) |
| lobster2/packet-arrays | 1 → 2 | [change note](perfection/changes/lobster2-p07-packet-arrays.md) |
| lobster2/table-scalars | 1 → 2 | [change note](perfection/changes/lobster2-t01-table-scalars.md) |
| lobster2/table-strings-and-bytes | 1 → 2 | [change note](perfection/changes/lobster2-t04-table-strings-bytes.md) |
| lua2/ranged-integers | 1 → 2 | [change note](perfection/changes/lua2-p03-ranged-int.md) |
| lua2/table-scalars | 3 → 4 | write and read range refusals distinguished |
| moo2/128-bit-integers-and-fixed-point | 1 → 2 | [change note](perfection/changes/moo2-p05-int128-fixed.md) |
| odin/ranged-integers | 1 → 2 | [change note](perfection/changes/odin-p03-ranged-int.md) |
| python2/packet-structs-and-unions | 1 → 2 | [change note](perfection/changes/python2-p08-packet-structs-unions.md) |
| rust2/128-bit-integers-and-fixed-point | 1 → 2 | [change note](perfection/changes/rust2-p05-int128-fixed-citation.md) |
| rust2/table-strings-and-bytes | 1 → 2 | [change note](perfection/changes/rust2-t04-table-strings-bytes.md) |
| scala/table-scalars | 2 → 3 | refusals at the declared bounds stated |

Scored only with the private ledger installed: cards whose front matter pins a per-language
ledger that is not in this repository (`cases_sha256:` with no `scoring/cases/<language>/<slot>.jsonl`)
hold `missing case ledger` on the public scorer by design.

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
| scala/fixed-form-core | MiniMax-M4 | bench-a-m4-nolimit | gate 1, referee green | pass (gate pass, referee green) |
| scala/fixed-form-core | deepseek-v4-pro | bench-a-dsv4pro-nolimit | gate 1, referee green | pass |
| scala/floats-and-compressed-floats | MiniMax-M4 | bench-a-m4-nolimit | gate 1, referee green | pass |
| scala/floats-and-compressed-floats | deepseek-v4-pro | bench-a-dsv4pro-nolimit | gate 1, referee green | pass |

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
| deepseek-v4-pro | bench-a-dsv4pro-nolimit | gate green, referee red | the defect itself: the runtime imports a generated file |
| deepseek-flash | bench-a-dsflash-900s | gate green, referee red | the defect itself: all four replies correct, refusals end in two newlines |
| deepseek-flash | bench-a-dsflash-diag | pass | void with the revision; it is not a revision 2 pass |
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
| rust2/128-bit-integers-and-fixed-point r1 | deepseek-v4-pro | bench-a-dsv4pro-900s | declares `Reason::NonZeroPadding`; the brief gives `NonzeroPadding` and says the driver matches the five variants exactly | the red stands |
| lobster2/128-bit-integers-and-fixed-point r1 | deepseek-v4-pro | bench-a-dsv4pro-900s | accepts a `uint128` write of a negative value and of a value above `2^128 - 1`; the brief says both refuse as `invalid_value` | the red stands |
| js2/128-bit-integers-and-fixed-point r1 | deepseek-flash | bench-a-dsflash-900s | reads the token line as `LAYOUT OP ...`; the brief gives `encode uint128 VALUE` | **void**: revision 1 of this card is void for every outcome (its `PATHS` line, above). The error was real; the result does not count |

### Leads examined, not card defects (left unchanged)

| card (r1) | model | run | finding |
|---|---|---|---|
| scala/integer-bits | deepseek-v4-pro | bench-a-dsv4pro-900s | Every case exits 1: the solution's hand-written JSON reader has no array case and the request's `params` holds one. The brief promises "one UTF-8 JSON request line" and shows `"params":...`; a reader of JSON must read JSON. Two other models pass from the same brief. The red stands. A later revision could show the `params` shape. |
| gdscript/strings-and-bytes | deepseek-v4-pro | bench-a-dsv4pro-900s | 16 of 19 cases wrong, starting with the decode of `hello`; the brief states the request and reply shapes these cases use, and two other models pass from it. No brief or gate fault was found. The red stands. |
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

### Rust table scalars revision 3

Revisions 1 and 2 collapse write-range and read-range refusals into framing damage, accept no observable test of decoded bit count, and leave added integer fields unspecified. Revision 3 distinguishes the native refusal cases, scopes the input to the integer Pilot wire, and requires the reader to skip a well-formed unknown integer field. The versioned private ledger checks both directions and the registered hook runs as a separate scorer observation. All previous outcomes belong to the superseded revisions.

## Rust table scalars, revision 4

The native driver reads the Rust module’s slot constant and the parent compares its value. The brief makes helper visibility the solver’s choice. Runtime wire behavior is unchanged. Earlier evidence identifies the revision and ledger it exercised.

## Rust table scalars, revision 5

The referee exercises writer ordering and the byte width of undeclared integer fields. Read and write use the same four-field runtime API.
