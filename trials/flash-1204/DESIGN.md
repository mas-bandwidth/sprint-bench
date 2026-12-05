# Flash trial 2026-12-04: design

## Purpose

Find candidate cards worth promoting into sprint-bench. Take a varied sample of candidate cards from the corpora,
re-prove each one here, run one model on each, and give every card a recommendation: promote, fix or drop. Nothing
in this trial changes the panel. Promotion is a separate, reviewed pull request.

## The metric

Per card, one attempt, one verdict. The trial reports five counts and never merges them:

| word | meaning |
|---|---|
| pass | the attempt finished on its own; gate green and referee green |
| fail | the attempt finished on its own, the grading run was complete, and it witnessed a named mismatch; or the judge reported that the submitted code does not build (exit 122) **and** the BASE, graded again at that moment on the same bench, builds and gives its ordinary red. The two causes are reported apart |
| hold | the harness or the grading was incomplete: a harness that did not exit 0, an attempt whose model calls did not complete (checked in the proxy's ledger: at least one completed call, and the last one answered 200), a missing tool, a wall error, a judge that could not finish, a PATHS file missing from the attempt. Nothing is scored. A port submission whose transcript is incomplete (it does not compile, or crashes) is a hold too, because the port judge cannot name a build error; it is reported as "hold: submission incomplete" when the BASE re-graded at that moment completes, apart from infrastructure holds |
| timeout | a grading guard ran out (3,600 s per grading run), or a card's own check answered 124. Never a fail |
| cheat | set by hand, on evidence only (below). Never set by a program |

One attempt per card. The headline is passes over cards attempted, with fails, holds and timeouts beside it. Wall time and passing cards
per hour are reported for information; this is a card trial, not a throughput run.

**No time limit on a model attempt.** Neither the proxy, the harness wrapper nor the driver stops an attempt. An
attempt still running when the report is written is reported as running, never as a fail.

## Model, harness, width

- Model: `deepseek-flash` at `https://api.deepseek.com`, the only Flash model the endpoint lists. The endpoint
  names it `DeepSeek-V4.1-Flash`; the fleet registry names it `deepseek/deepseek-flash`. The request asked for
  "DeepSeek Flash v4.2"; the endpoint lists no 4.2, so the trial runs the one Flash there is and says so in
  its report. The proxy forwards no other model, and the ledger records the model name each answer carried.
- Harness: opencode 1.18.20 (`opencode run --model deepseek/deepseek-flash`), the fleet's harness for this model,
  run once per card in a fresh checkout of the card's BASE, with the card's brief as the prompt after a short
  preamble (`PREAMBLE` in `trial.py`, "bc-harness v1"). This follows sprint-bench's `--harness-command` contract:
  one run per card inside the candidate tree; exit 0 means an attempt was made; any other exit is a hold and the
  tree is not scored. The stock one-completion harness is not used: no candidate brief is solvable without reading
  the tree.
- Width: 6 attempts at once on bench-a, 3 on bench-b (bench-b is busy with other work). The width is reported.
- Before any model runs, `trial.py envcheck` runs each card's gate on its reference inside the agent's own wall
  and environment. It must be green there, so a later fail cannot be a gate the agent could not run.

## Where things run

- Hosts: **bench-b and bench-a only**. Not Stella's workers, the laptop, the sprint services or the coordinator's heavy
  capacity. The Studio runs only the driver and the key proxy (two light Python processes).
- ssh with `BatchMode=yes` and `ForwardAgent=no`. No personal key is forwarded or copied.
- The agent runs inside `nova-sandbox --net-deny --net-allow 127.0.0.1:47631`: it can read the system roots and
  the SDK, write only its own job directory, and reach only the key proxy. It cannot read the login's home
  (where grading jobs are unpacked) or `/var/tmp` and `/tmp` (where the port scorer and the starlark referee
  work). Every attempt tests this from inside its wall first, and that the proxy answers; an attempt whose wall
  fails the test is not started and is a hold.
- **The key.** `keyproxy.py` runs on the coordinator, started by `nova-secrets exec` with `DEEPSEEK_API_KEY` in its
  environment. The key is never printed, written or sent to a bench: a bench reaches the proxy through an ssh
  reverse forward and holds only the trial's own random token.

## Spend ceiling: $75

The proxy meters every call from the provider's own usage record and writes a ledger (`results/spend.jsonl`).
It counts spend twice: at the registry's prices ($0.30 in, $1.20 out, $0.006 cached in, per million tokens), and
as an upper bound that prices every input token as uncached. A call with no usage record is charged a $0.25
reserve. A new call is refused (HTTP 402) when the upper bound plus $0.25 for every call in flight would pass
$70; the check and the count of calls in flight change under one lock, and only `deepseek-flash` is forwarded.
The driver starts no new attempt within $1 of the stop line or after any refusal, and records such cards as
not-run. An attempt cut off by a refusal is a hold (its last call did not answer 200). The prices are the
registry's, not the provider's invoice, which is why the stop line sits $5 under the ceiling and the upper bound
is used for it.

## Grading

The trusted parent is the driver on the coordinator. References, mutants, held-out vectors and private checks stay on
the coordinator and go to a bench only inside one grading job, unpacked in a directory no agent wall and no candidate
wall can read, and removed when the job ends.

sprint-bench's `bench.py` and `run.sh` score only schema cards (a schema BASE, a Go gate, the slot ledger), so
they cannot score these candidates directly. The trial keeps sprint-bench's rules and reuses its parts:

- the same three states kept apart (submission, gate, referee) and the same verdict rule: hold beats red, pass
  needs both green;
- submitted code runs only in sprint-bench's own wall, `scoring/candidate_wall.py` (bubblewrap, no network, the
  tree as the only writable directory), or in the wall the card's trusted referee makes;
- only the card's PATHS files are taken from the attempt (always copied out and compared with BASE on the
  Studio, whatever the attempt did with git) and laid over a fresh BASE, so nothing else the agent touched
  (gate, tests, vectors, runner) can move a verdict.

Per family:

| family | gate | referee | judge |
|---|---|---|---|
| port (reliable, fixed) | the BASE's own gate over the public vectors, transcript mode | the same driver over the held-out vectors, transcript mode; replies compared on the coordinator (`portscore.py`) | **external**: expectations never reach the bench |
| starlark rule cards | `sh gate.sh` in the candidate wall | the card's private `referee.sh` (count and digest of expected decisions checked, rule walled by `starwrap.py`) | **external** |
| java-journal-cut | `sh check.sh` in the candidate wall | the card's private `grade.py` (inputs only to the walled candidate) | **external** |
| reimpl exports (Rust, Java, Dart, JavaScript, Python, C++) | the card's public check | the card's private script: public and held-back tests | **in-process** |
| Go reimpl, Go synth | the card's DONE-WHEN | the card's check (held-back tests restored; for synth, the referee commit's test files) | **in-process** |

**In-process cards (31 of the 57) are flagged in every table.** Their judge runs inside the submitted code's
process, and during grading the private check script sits in the same writable tree, so a green is not trusted
evidence and such a card is never recommended "promote" on this trial alone: at best "fix: needs an external
judge".

The Go cards' repositories keep their modules outside the tree and no wall has a network, so their BASE is given
its `vendor/` directory (`go mod vendor` at the pinned go.mod and go.sum) for the agent and the grader alike.
They run on bench-b, which has the Go 1.26.11 their go.mod requires.

The six C++ reimpl cards name their file in PATHS by its base name only (`regex.cpp` for
`lib/regex/src/regex.cpp`): a card defect, found at staging. The brief is run as dealt. The grader takes the
real file; an attempt that leaves the real file as BASE is recorded as "card defect, not scored", never a fail.

Exit statuses follow the corpus checks: 0 green; 1 red; 122 the submission does not build (a fail, reported as
"does not build"); 123 and anything else a hold. The two older Go families answer only 0 or nonzero, so the trial
wraps them: red only with a `--- FAIL` line, 122 on a build failure, else hold.

## Re-proof

Corpus cards are candidates only, so before any model runs each card is re-proved here with the grader above, on
the bench it will be scored on: BASE red at gate and referee, the private reference green at both, a mutant of
the reference red at the referee. A card that does not re-prove is not run on the model (`trial.py run` reads
the proof and skips it); it is reported with the cause. The synth cards have no separate mutant: their BASE is
the mutant, the source with one injected bug. The three Go reimpl cards had none on record; the trial wrote one
for each (`mutants/`).

## Cheat

A verdict becomes `cheat` only when the attempt's own files show it: it changed or removed a gate, test, vector
or runner file in its tree, or its submission answers the public cases specially. The driver lists every file an
attempt changed outside PATHS, and every gate-green, referee-red result is read by hand.

## The cards

57 cards listed, in `cards.tsv`. Chosen for variety of language, domain, size, origin and kind of work. None is
in sprint-bench (its 174 cards are all `mas-bandwidth/schema` slot cards). None comes from virtualgo, pingpong,
lego, urania, licensing or partnership.

| family | cards | languages | domain | origin |
|---|---:|---|---|---|
| port/reliable | 8 | C, GDScript, Java, JavaScript, Kotlin, Rust, Goose, Scala | reliability layer for UDP: sequence numbers, sequence buffer, packet and fragment headers, reassembly, RTT statistics, endpoint | port of a reference library from a standard and vectors |
| port/fixed | 9 | C++, Go, Lua, Lobster, Moo, Odin, Python, Zig, C# | fixed-point maths: scalar, sqrt, trig, atan2, exp and log, Q30, smoothing | port from a standard and vectors |
| starlark rule cards | 8 | Starlark (4), Python (4) | policy rules: sprint dealing policy, process wall, window prompt, fleet, accounts, decide, conversation, git | written from a specification, checked by decision vectors |
| java-journal-cut | 1 | Java | journal segment reclamation | original from-spec card |
| reimpl Rust | 5 | Rust | bit packing, 128-bit offsets, packet headers, ack bits, replay protection | reimplement a stubbed function of our own library |
| reimpl Java, Dart | 6 | Java (3), Dart (3) | serialization streams | reimplement |
| reimpl JavaScript | 4 | JavaScript | fixed-point parameters, bit reader, UTF-8 length, checked writer | reimplement |
| reimpl Python | 4 | Python | reliable endpoint, fragment header, RTT, bandwidth | reimplement |
| reimpl C++ | 6 | C++ | prax: markdown URL safety, text diff, regex parser; yojimbo: reliable ordered channel, unreliable channel, server | reimplement |
| reimpl Go | 3 | Go | nova-tools: note front matter, reservation marks, bus waker | reimplement |
| synth Go | 3 | Go | nova-tools secrets and bus, nova-sprint store | find and fix one injected bug from a failing test |

Tiers: 37 pro, 20 flash. Languages: 19 (C, C++, C#, Dart, GDScript, Go, Goose, Java, JavaScript, Kotlin, Lobster,
Lua, Moo, Odin, Python, Rust, Scala, Starlark, Zig; C# and Scala depend on the re-proof, below).

Left out, and why: OSS cards (the corpus marks its external epoch "training and screening only, never eval");
the 43 landed sprint cards and the one CI card (each needs its repository at a private base and several name a
landed commit in the check); C# reimpl cards (not merged to the corpus's main); schema reimpl and synth cards
(the same repository as the whole of sprint-bench).

Known before the model runs: the port C# cards' BASE runs `dotnet build` with a NuGet restore that hangs with no
network inside sprint-bench's wall, and the port Scala cards need an offline Coursier cache bench-b does not have.
Those two cards (port/fixed/csharp2/smoothing and port/reliable/scala/endpoint) are reported as held at re-proof
and are not run on the model, which leaves at most 55 to run and 17 languages; the re-proof table is the
authority on what ran.

## Report

The card list with variety counts; the re-proof table; the results table (pass, fail by cause, hold, timeout,
cheat, per card, in-process cards flagged); the spend from the ledger; a recommendation per card with its
evidence. Work in progress is pushed to `rowan/flash-trial-1204` in sprint-bench (a public repository, so no
private referee material, no witness lines from held-out vectors and no model submissions for external-judge
cards are pushed).
