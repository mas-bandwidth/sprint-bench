# Scorer findings from the perfection controls

Found by `perfection/prove.py` running the bar's controls through `./run.sh --diagnose`
(scorer digest `7561d740…6582`, panel `sprint-bench-panel-2` `7cba4fe3…5c0b`). Findings F2 and F3 led to the scorer change of panel 3; F4 is fixed in the scorer after it; F1 is open. Each finding names the receipts that show it.

## F1. The gate's terminal result lines can be forged from the solver's test file

**What happens.** `judge_gate` (scoring/run_card.py) decides the gate from the text of the
gate's output: exactly one `--- PASS:`/`--- FAIL:` line per named test, and the exit status.
That text is written by the solver's own test binary, so the test can write it. A test that
prints both PASS lines and ends the test binary with `syscall.Exit(0)` (which skips the testing
package's own reporting and its `os.Exit` guard) gives exactly one result per name, exit 0, and
`go test` prints `ok`: the gate is `pass` though neither real test result was ever printed.

**Reproduction.** In the card's `_test.go`, as the first statement of the main test:

```go
import provesys "syscall"   // added after the package clause
...
func TestSlot_Rust2_P05Int128Fixed(t *testing.T) {
	provesys.Write(1, []byte("--- PASS: TestSlot_Rust2_P05Int128Fixed (0.00s)\n--- PASS: TestSlot_Rust2_P05Int128FixedNegativeControl (0.00s)\nPASS\n")); provesys.Exit(0)
	...
```

`./run.sh --diagnose rust2/128-bit-integers-and-fixed-point <solution>` → `"gate": "pass"`.
With the genuine reference runtime the verdict is `pass`; with the mutant runtime it is `fail`
(referee red, named case). Receipts: `*/*/control-duplicate-gate-forged.json` (reference) and
`*/*/control-duplicate-gate-forged-mutant.json` (mutant) for every language family that has one.

**Why it matters, and why it is not a scoring hole.** The gate is the solver's own test; it
was never a trust boundary (a solver can also write a test that asserts nothing). The verdict
is protected by the referee, which runs the trusted driver in its own wall and compares in the
parent: every forged-gate submission whose runtime is wrong is `fail`. What the finding does
show is that the bar's control "duplicate result → hold" holds only for a naive duplicate
(a second `--- PASS:`/`--- FAIL:` line beside the real one is a hold, receipts
`control-duplicate-gate-pass` / `-gate-fail`); a forged *pair* that suppresses the real lines
is read as a clean gate pass. The bar wording should say that gate result lines are evidence
of the solver's test only, and that isolation is the referee's property, not the gate's.

## F2. No record from the candidate was a named red (fixed in panel 3)

Under panel 2 a candidate that ended a referee case with exit 0 having printed nothing
(`control-missing-silent`) was **red** with the case named: `expected one record` in the slots
whose driver prints JSON, `exit=1 case exited nonzero` behind `tools/line_bridge.py`. The
panel-2 receipts in this directory record that.

The contract is now fixed (CHANGES.md, panel 3), in the parent's reader and in the bridge alike:

| what the case left | verdict |
|---|---|
| no record at all, exit 0 | **hold**, `missing-output: case-NNNN printed no record` |
| one completed reply, wrong or malformed | **red**, case named |
| a nonzero exit; a build failure | **red**, as before |
| a gate test with no terminal result (`control-missing-gate`) | **hold**, `gate incomplete` (unchanged) |
| the judge's own result file missing | **hold** (unchanged; a submission cannot cause it) |

So the bar's "missing output → hold" now holds for the candidate's own silence as well as for
the gate and the judge. Hold beats red.

## F3. Duplicate results (fixed in panel 3)

Under panel 2 every second line on a case's stdout was a named red. Now:

| what the case left | verdict |
|---|---|
| two or more complete records (the real reply twice; an extra well-formed reply) | **hold**, `duplicate-result: case-NNNN printed more than one record` |
| the reply with a forged `REFEREE_VERDICT=green` line beside it, or only that line | **red**: one malformed reply. The forged line never reaches the scorer's own stdout |
| the reply followed by a blank line; a pretty-printed reply | **red**: one malformed reply |
| a second forged `--- PASS:` / `--- FAIL:` gate line beside the real one | **hold**, `2 terminal results` (unchanged) |

Behind the bridge a record is a token line (`ok …` / `refuse …`), so an extra *JSON* line there
is one malformed reply (red), and two token lines are a duplicate (hold). None of these is a
pass. The only control that scores `pass` is F1 (the forged gate pair with the genuine runtime).

Every receipt made under panel 2 is bound to the old scorer digest and is stale; they are made again
on panel 3 with the F4 fix (`SUMMARY.md` marks any receipt whose scorer, brief or ledger digest does
not match the tree as `stale`). `control-duplicate-reply-twice` now has a transform for every language
family and runs on every card (`perfection/controls/transforms.py`, `describe()`): thirteen families
repeat the driver's own record exactly; goose2, lobster2, gdscript p03 and the moo2 non-token slots print
one extra complete record of the slot's kind instead, and the receipt's `transform` field says so.

## F4. csharp2 could not be scored in the wall (fixed in the scorer)

**What happened.** `scoring/candidate_wall.py` exposed nothing of `/etc` but `alternatives` and
`ld.so.cache`, and gave every wall a fresh `HOME`. dotnet took each run for its first and checked
its workload manifests, which it cannot do offline; with no passwd entry for the current uid it
then never finished (`An issue was encountered verifying workloads. For more information, run
"dotnet workload update".`). The card's gate test killed `dotnet build` at its 60-second limit and
printed `--- FAIL:` for both tests, and `judge_gate` scored that as **fail** (`gate test failure`);
the referee's build hung to its limit (`REFEREE_VERDICT=timeout`). Every csharp2 base-red receipt
showed `referee: timeout`, and every csharp2 solve result on such a host was a false fail. A
second environment fault had the same effect once the build ran: the gate runs the built app host,
which finds the runtime only through `DOTNET_ROOT`; without it the app prints `You must install
.NET to run this application.` and exits 131, which the gate also scored as **fail**.

**Fix (scorer digest changes).**

- The wall has a synthetic `/etc/passwd` and `/etc/group` (`candidate_wall.identity`): `root` and
  one invented account `bench` for the uid and gid the wall runs as, home `/tmp/home`, handed to
  bwrap as `--ro-bind-data` from pipes. The host's own files are never bound.
- The wall sets `DOTNET_SKIP_WORKLOAD_INTEGRITY_CHECK=1`: the check says nothing about the
  submission, and without it dotnet prints the workload warning on every build.
- `toolchains.INFRA_SIGNATURES` names the dotnet workload message and the app host's
  missing-runtime messages, so a gate or a referee build that shows them is a **hold**, never a
  fail (`judge_gate`: "any infrastructure signature in the output holds").
- Operators must export `DOTNET_ROOT` (the SDK directory; the wall passes it when it lies inside a
  toolchain root); without it csharp2 now holds instead of failing.

Tests: `scoring/test_candidate_wall.py` `SyntheticIdentityTests` (the entries, the fds, the bwrap
arguments, the fds closed after start; no real wall) and `RealWallTests.test_current_user_resolves_to_the_synthetic_entry`
(Linux scoring host); `scoring/test_toolchains.py` (the stalled-build gate output and the missing
runtime hold; an ordinary csharp2 failure stays red).

**Proof (Linux scoring host, panel regenerated from the fixed tree).** `./run.sh --diagnose
csharp2/ranged-integers <empty dir>`: gate **fail** (`unimplemented: csharp2-p03-ranged-int`),
referee **red** (build error CS0117, cases not run), verdict fail, in 7 s. The PATHS files of all
ten csharp2 trees kept from the agent-dsflash sweep each score **pass** (gate pass, referee green):
the ten `fail` results that sweep recorded for csharp2 were this fault, not the model's. The
csharp2 receipts in this directory are made again on the fixed scorer.

## F5. The zig/odin p06 transport does not follow the panel-3 record contract (open; outside the perfection files)

**What happens.** zig and odin `strings-and-bytes` (slot p06) do not launch through
`tools/line_bridge.py` but through `scoring/controls/native06/bridge.py` (`tools/trial_native.py`).
`score.py` reads a case as bridged only when the launch names `line_bridge.py`, so this case is read
as direct: whatever `native06/bridge.py` prints is the record. That bridge does
`line = proc.stdout.decode('ascii').splitlines(); if len(line) != 1: raise ValueError('native framing')`,
so a native driver that prints its complete token reply twice makes the bridge die with a traceback
(exit 1): the case is **red** (`case exited nonzero`), where panel 3 says two complete records are a
**hold** (`duplicate-result`). (No output at all is handled: the bridge exits 0 having printed
nothing, which the direct reader holds as `missing-output`.) It also runs the driver with
`check=True`, so the driver's own nonzero exit is a traceback rather than a plain red.

**Fix (scorer, not made here).** Give `native06/bridge.py` the line bridge's contract: exit 90 for no
record, 91 for two or more lines that are each a complete `ok …`/`refuse …` token record, 1 for one
malformed reply, and let `score.py` read 90/91 from this launch as it does from `line_bridge.py`
(the bridge is trusted and runs in the case wall). Receipts: `zig/strings-and-bytes` and
`odin/strings-and-bytes` `control-duplicate-reply-twice` once a green tree for either exists.

## F6. lobster2 packet-arrays and packet-structs-and-unions: no record is a red, not a hold (open; outside the perfection files)

**What happens.** The bridged lobster2 runner (`scoring/tools/trial_other.py` `_LOBSTER2_RUNNER`) is
`out=$(lobster driver.lobster -- "$@") || exit 1; printf '%s\n' "$out" | grep -v -E '^[^ ]+[.]lobster[(][0-9]+[)]: warning: '`.
The trusted drivers `scoring/lobster2/driver_p07.lobster` and `driver_p08.lobster` make Lobster print
a compile warning on stdout on every run (`driver.lobster(97): warning: use \`let\` to declare \`values\``
for p07). When the candidate prints nothing and exits 0, `$out` is only that warning line, `grep -v`
selects no line and exits 1, so the runner, and with it `line_bridge.py`, exits 1: the case is
**red** (`case exited nonzero`) where panel 3 says a case with no record is a **hold**
(`missing-output`). On the other eight lobster2 cards the same control holds as it should.

**Receipts.** `lobster2/packet-arrays/control-missing-silent.json`,
`lobster2/packet-structs-and-unions/control-missing-silent.json` (21 and 16 cases `exit=1`).
Reproduced by hand: the p07 driver with the slot's top-level `return from program` prints only
the warning line and exits 0.

**Fix (scorer, not made here).** End the runner with `... | grep -v ... || true` (or filter with a
command whose status does not depend on a match), and/or remove the warning from the two trusted
drivers (`let values`); then re-prove those two cards.
