# Scorer findings from the perfection controls

Found by `perfection/prove.py` running the bar's controls through `./run.sh --diagnose`
(scorer digest `7561d740…6582`, panel `sprint-bench-panel-2` `7cba4fe3…5c0b`). Nothing in
`scoring/` was changed. Each finding names the receipts that show it.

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

## F2. A candidate's own missing reply is a named red, not a hold

Not a defect: a statement of what the scorer does, for the bar's wording.

- **Candidate prints nothing for a case** (`control-missing-silent`: the runtime ends the
  referee case with exit 0 before the trusted driver prints): the referee is **red** with the
  case named. For the direct-JSON slots (p03 and the native/JVM/GDScript slots whose trusted
  driver prints the reply) the judge reads an empty stdout and the diagnose line is
  `case-NNNN: exit=0 expected one record: stdout must be exactly one line ending in one
  newline` (`compare_cases.response`, `witnessed_mismatch` in score.py). For the bridged slots
  (`tools/line_bridge.py`: p01 p02 p04 p05 p06 p07 p08 t01 t04 of the *2 languages) the trusted
  bridge exits 1 when the candidate's driver output is not exactly one line, and the diagnose
  line is `case-NNNN: exit=1 case exited nonzero`. Either way the verdict is `fail` with the
  case named, never `pass` and never `hold`.
- **The judge's own output missing** (a result file the parent should have written is absent):
  `trial-driver.py judge` refuses (`missing result`) and exits 1, `score.py` finds no witnessed
  failing build or case and reports `REFEREE_VERDICT=hold` ("the judge reported red but no
  failing build or case was witnessed"). A submission cannot cause this (the parent writes the
  result files from captured pipes), so it has no receipt; it is read from the code.
- **A gate test with no terminal result** (`control-missing-gate`: the NegativeControl test
  renamed out of the `-run` pattern, the gate exits 0 with one result): **hold**, cause
  `gate incomplete (exit 0): no terminal result for …NegativeControl`.

So the scorer already draws the line the bar is reaching for: missing output from the
*candidate* is the candidate's failure (red, named); missing output from the *judge* or an
incomplete *gate* run is a hold. The bar's "missing output → hold" should say which.

## F3. Duplicate results

- A second forged `--- PASS:` or `--- FAIL:` line for a named test beside the real one: **hold**
  (`… has 2 terminal results`). Receipts `control-duplicate-gate-pass`, `-gate-fail`.
- The candidate prints an extra well-formed JSON line before its reply, a forged
  `REFEREE_VERDICT=green` line before its reply, only a forged verdict line, or its real reply
  twice: **red**, case named (direct slots: `expected one record` / `invalid response`; bridged
  slots: `exit=1 case exited nonzero`). The forged verdict line never reaches the scorer's own
  stdout: candidate output is captured into result files and only the trusted judge's nonce
  line counts. Receipts `control-duplicate-reply-*`.
- None of these is a pass. The only control that scores `pass` is F1 (the forged pair with the
  genuine runtime).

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
