# Scorer findings from the perfection controls

Found by `perfection/prove.py` running the bar's controls through `./run.sh --diagnose`
(scorer digest `7561d740…6582`, panel `sprint-bench-panel-2` `7cba4fe3…5c0b`). Findings F2 and F3 led to the scorer change of panel 3; F1 and F4 are open. Each finding names the receipts that show it.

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

Every receipt made under panel 2 is bound to the old scorer digest and is stale: all of them are
being made again on panel 3, and `control-duplicate-reply-twice` is being given a transform for
every language so each family has its own duplicate-result receipt.

## F4. csharp2 cannot be scored in the wall: dotnet hangs without /etc/passwd, and the gate calls the hang a failure

**This makes every csharp2 result on a host like bench-a a false fail (10 cards).**

**What happens.** `scoring/candidate_wall.py` binds `/usr`, `/bin`, `/sbin`, `/lib*`,
`/etc/alternatives` and `/etc/ld.so.cache`, and nothing else of `/etc`. Inside that wall
`dotnet build` (SDK 10.0.403 at `/home/nova/sdk`) never finishes: it prints `An issue was
encountered verifying workloads. For more information, run "dotnet workload update".` and
waits. With `/etc/passwd` and `/etc/group` bound read-only it builds in 3 seconds.

- **Gate.** The card's own Go test runs `dotnet build Prog.csproj` with a 60-second limit and
  reports `dotnet [build Prog.csproj -v q] failed: signal: killed` as a `--- FAIL:` for both
  tests. `judge_gate` sees two named FAIL lines and a nonzero exit and returns **fail** ("gate
  test failure"). `toolchains.infra_signature` does not know the dotnet workload message, so an
  environment hang is scored as the solution's failure. It should be a hold.
- **Referee.** The referee's `dotnet build driver.csproj` hangs until the build limit (240 s):
  `REFEREE_VERDICT=timeout`. Every csharp2 `base-red` receipt shows `referee: timeout`
  (`perfection/receipts/csharp2/*/base-red.json`, about 250 s each), so no csharp2 card can meet
  bar item 1 ("BASE red at the referee") or ever score pass on this host.
- **Tonight's sweep.** All eight agent-dsflash csharp2 results so far are `fail` with exactly
  this gate output (`gate_output` in `~/perfect-100/runs/agent-dsflash.json.jsonl` on bench-a).
  They are infrastructure, not model failures.

**Reproduction (bench-a).** With the scorer's own wall, a two-file project:

```
cd sprint-bench; python3 -I - <<'PY'
import sys, os, subprocess; sys.path.insert(0, "scoring"); import candidate_wall
from pathlib import Path
d = Path("/path/to/dir/with/driver.csproj+driver.cs+slot_p03-ranged-int.cs")
argv = ["dotnet", "build", "driver.csproj", "-c", "Release", "--nologo", "-o", "out"]
cmd = candidate_wall.command(argv, d, dict(os.environ)); i = cmd.index("--")
subprocess.run(cmd, timeout=60)                                                   # TimeoutExpired
subprocess.run(cmd[:i] + ["--ro-bind", "/etc/passwd", "/etc/passwd",
                          "--ro-bind", "/etc/group", "/etc/group"] + cmd[i:], timeout=60)  # rc 0 in 3 s
PY
```

Binding `/etc/hosts` + `/etc/resolv.conf`, or `/etc/ssl`, does not help; `/etc/passwd` +
`/etc/group` (or all of `/etc`) does. Outside the wall with only the network unshared
(`bwrap --dev-bind / / --unshare-net`) the same build takes 3 s, so the network is not the
cause. Not fixed here (scoring/ is not ours to edit): the fix is a scorer change (bind
`/etc/passwd` and `/etc/group`, or give the wall a synthetic passwd entry), plus the dotnet
message in `infra_signature`, then a re-score of every csharp2 result.
