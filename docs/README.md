# sprint-bench

Proven trial cards and scoring for testing coding work. This is the full
guide; the top-level [README](../README.md) is the short version.


A public benchmark of small, self-contained implementation tasks ("cards")
for coding agents and models. Each card is one feature of one language
backend of [mas-bandwidth/schema](https://github.com/mas-bandwidth/schema)
(a schema compiler with seventeen code generators): a brief, a pinned
upstream commit, a public test gate, and a referee that scores a solution
against a fixed set of request/response cases.

The cards measure the sort of work a coding agent does in a real
repository: read the spec, find the pre-wired slot, implement one construct
exactly (wire formats, bounds, refusal behaviour), and make both the public
gate and a strict referee pass without touching anything else.

## How the cards relate to nova-sprint

A card here is a stand-alone sprint card in the sense of
[nova-sprint](https://github.com/mas-bandwidth/nova-sprint), the public
system these cards were made for: it declares `NEEDS: none` (nothing
else must land first), pins a fixed `BASE` commit of the repository it
works on, and carries two checks — a public gate (`DONE-WHEN`) and a
referee that scores a solution against fixed cases. nova-sprint runs
cards like these across many agents, models and machines at full
width, keeping the work in the cards rather than in any model's
context, and reviews every result before it merges.

sprint-bench is that same unit of work, published with its scoring:
the cards under `cards/` are the ones that were run at full width and
proven under the rule below, and anyone can re-run and re-score them
locally with the runner in this repository.

## The proven rule

Every card in `cards/` is **proven**: a genuine reference implementation,
written from the brief and the pinned BASE tree alone, turns both the
card's public gate (`DONE-WHEN`) and the referee green, while the
unmodified BASE tree fails both. Card bodies are published as they were
proven, with exactly one mechanical change: toolchain paths in `TEST`/
`DONE-WHEN` lines are environment variables (`$JAVA_HOME`,
`$JUNIT_CONSOLE`, `$GODOT`, `$GOOSE`, `$GOOSE_STDLIB`, `$LOBSTER`), set
by the runner from your `PATH`. Nothing else differs.

Each body opens with a `tier:` line (`tier: pro`) from the original
brief format. It names the trial tier the card was proven under and
carries no scoring meaning here. A card is only as hard as its brief: everything a
solver needs is in the brief or in the schema repository at the pinned
commit (see [CARD-QUALITY.md](CARD-QUALITY.md) for the defect classes this
rule caught while the cards were made).

## Layout

- `cards/<language>/<feature>.md` — the 174 proven cards. Front matter
  names the language, feature, slot, the pinned schema commit (`base`),
  and a canary GUID (below). The body is the brief a solver receives.
- `scoring/` — the referee: the trial driver, per-language build/launch
  recipes and protocol adapters, and the **complete** case ledger for
  every slot (`scoring/cases/<slot>.jsonl`: request/response pairs,
  including the accept and refusal cases the proofs were scored against).
- `run.sh` — the local runner (below).
- `benchmarks/` — standard benchmark cards (MMLU-Pro, GPQA Diamond,
  AIME, IFEval, LiveCodeBench) and their shared `benchmarks/run.py`
  verifier/runner, fetching datasets by pinned URL and SHA-256 rather
  than copying them, for licence reasons. See
  [benchmarks/README.md](../benchmarks/README.md).
- `canaries.json` — the index of canary GUIDs, one per card and case file.

## Running the whole benchmark

`./bench` runs every card (or a `--lang`/`--limit` subset) against an
endpoint at a chosen width:

```sh
./bench --width 8 --api openai --base-url https://your-endpoint --model your-model
./bench --width 8 --api anthropic --base-url https://your-endpoint --model your-model
```

For each card it exports the pinned BASE, makes one agent attempt,
writes the attempt's files, and scores with the same gate and referee
as `./run.sh`. Attempts run `--width` at a time (default 8). The report
is the per-language table of cards passed, the wall time, and **passing
cards per hour** at that width; the full record, one entry per card
with its gate exit, referee verdict and seconds, lands in
`bench-results.json` (override with `--out`).

**The stock harness** (`bench-harness v1`) is deliberately small so
results are comparable: one greedy (temperature 0) completion per card,
no retries, no tools, which must answer with exactly one JSON object
mapping each of the card's `PATHS` files to its complete new contents.
Anything else is a failed attempt. **Comparability rule:** a score is
only meaningful with its harness, model and width. Report all three.
Scores from different harnesses are not comparable.

To use a real agent harness, pass `--harness-command 'cmd'`: it runs
once per card inside the candidate tree with the card brief on stdin,
and whatever files it leaves behind are scored. The command must exit 0
when it has made its attempt; any other exit (not found, a crash, a
kill) is a `hold` and nothing is scored, so an untouched BASE is never
graded as the model's work. Name the harness and
its version in any report, as the rule above requires.

`--base-url` is the endpoint root, with or without a trailing `/v1`
(both accepted; `/v1/chat/completions` or `/v1/messages` is appended).
The API key comes from the environment variable named by
`--api-key-env` (`OPENAI_API_KEY` or `ANTHROPIC_API_KEY` by default);
when it is unset no key is sent, which suits local endpoints — hosted
endpoints need the variable set. Every verdict carries its reason: each entry in `bench-results.json` has
`gate_output` (the gate's own stdout and stderr: compiler lines, test
failures) and `referee_output` (the referee's verdict and, on red, one
line per scored case), the last 6,000 characters of each. Each entry keeps three states apart: `submission` (`made`, or `none:` and why — with `harness_exit` when a harness command ran), `gate` and `referee`. Each card's
entry is also appended to `<out>.jsonl` the moment it finishes, so a run
that is stopped keeps every verdict so far. `--keep-candidates DIR` copies
each attempt's tree to `DIR/<language>_<slot>`, ready for
`./run.sh --diagnose <card> DIR/<language>_<slot>`.

`--limit N` takes the first N cards
in alphabetical order; `--cards lang/feature,lang/feature` names
specific cards.
`--card-timeout` (seconds, default 900; 0 for no limit) bounds one
attempt's endpoint call and gate; the referee gets four times that. An
attempt that runs out of time is reported as `timeout`, never as a
failure, and the report counts fails, holds and timeouts separately.

## Running a card

```sh
./run.sh cards/python2/ranged-integers.md /path/to/solution
./run.sh python2/ranged-integers /path/to/solution
```

A solution is a directory of files at schema-repository-relative paths
(the card's `PATHS`, typically one generator hook, one runtime file, one
test) — for example the changed files copied out of a working checkout.
The runner:

1. exports the card's pinned `base` commit of `mas-bandwidth/schema` —
   fetched by its `sprint-cards/<language>` tag in that repository (the tags keep their original name; one
   tag per language, at the pin; the runner verifies the fetched commit
   is the pin) and cached under `~/.cache/sprint-bench` (override with
   `SPRINT_BENCH_CACHE`),
2. overlays the solution directory on that export,
3. runs the card's `DONE-WHEN` gate in the result, and
4. scores it with `scoring/score.py` against the slot's full ledger.

The last line of output is one JSON object:

```json
{"card": "python2/ranged-integers", "slot": "p03-ranged-int", "revision": 1, "base": "711a162d8021ad1486f554f8e95c0af52dabac31", "gate_exit": 1, "gate": "fail", "referee": "red", "cases": 14, "verdict": "fail", "cause": "gate: --- FAIL: TestSlot_Python2_P03RangedInt", "panel": "<panel digest>"}
```

`verdict` is one of four words, and `cause` says why whenever it is not
`pass`:

- `pass`: both of the card's tests printed `--- PASS` (exact names, one
  result each), the gate exited 0, **and** the referee ended on one green
  verdict line with exit 0.
- `fail`: a witnessed, named failure in a complete run — a `--- FAIL:`
  for one of the card's two tests with the other also reported, a
  candidate that does not compile (named as a build error), or a referee
  case whose reply is wrong.
- `hold`: the scoring is incomplete or the machine stopped it — a missing
  tool or pinned dependency, a download error, a gate or referee that
  was killed, a test with no result, a `--- SKIP:` (never a pass, not a
  failure), a harness command that did not exit 0, or any nonzero exit
  without a named failure. Hold beats red, and a held card is not
  scored: fix the cause and run it again.
- `timeout`: a time limit ran out. A timeout is its own category and is
  never a failure.

`./run.sh` exits 0 only on `pass`; scripts should read the JSON line
either way. `cases` is the number of rows in the slot's ledger (the referee
judges every scored row; a green verdict means all of them matched,
including the refusal cases). To run only the referee on a prepared tree:
`python3 scoring/score.py <language> <slot> <candidate-dir>`.

**Scoring on Linux.** Install bubblewrap at `/usr/bin/bwrap` on a host that
permits user, mount, PID and network namespaces. The gate, referee build and
each referee case get separate namespaces with a writable copy of the
submission, private temporary storage and read-only system tools. Each case
gets its own input. The parent keeps expectations, captured outputs and the
verdict. A wall setup failure produces a hold.

For toolchains installed outside the system directories, set
`SPRINT_BENCH_TOOLCHAINS` to a colon-separated list of dedicated tool
directories and put their executables on PATH. Each listed directory is
visible to submitted code. Use installations containing only public tools.
For Scala, prepare the locked offline Coursier cache before scoring.
A custom `--harness-command` is an operator-supplied solver launcher. Run
the solver and any tests it invokes in their own isolated environment.
The scoring wall starts when the launcher hands back the submission.

**Diagnosing a red referee.** `./run.sh --diagnose <card> <solution>`
prints one line per scored case (its exit code, the mismatch or the
failure that stopped it, and a stderr tail) before the final JSON
verdict line, which stays last.

**Coverage.** The shipped drivers score all 174 (language, slot) pairs:
every card in `cards/` can be gated and refereed with what is in
`scoring/`.

## Revisions and the panel

A card's front matter may carry `revision: N` (absent means 1). A brief
or ledger is never changed in place without raising it, and
[CHANGES.md](../CHANGES.md) records each change with the past results it
voids ([VOID.tsv](../VOID.tsv) is the same list for scripts). A fixed
revision replaces the broken one.

`panel.json` is the panel: every card with its revision, BASE, brief
SHA-256 and ledger SHA-256, a digest of the scoring code, and one panel
digest over all of it. Every result names the panel digest; two runs are
comparable only when they name the same one. `python3 scoring/panel.py
check` fails when the tree no longer matches `panel.json`, and
`python3 scoring/lint_cards.py` checks every card's `PATHS` and gate
line against its pinned BASE.

## Toolchains

Every card needs `git`, Python 3.11+ and Go 1.26 (the schema repository
and its gates are Go). Per language, on `PATH`:

| Language | Also needed |
|---|---|
| kotlin | JDK 21, Kotlin 2.4.21, JUnit Platform Console standalone jar (`JUNIT_CONSOLE`) |
| scala | JDK 21, scala-cli 1.19, and the pinned Scala 3.10.1 / MUnit 1.2.1 artifacts in a coursier cache: run `python3 scoring/toolchains.py scala fetch` once (40 files from Maven Central, each checked against `scoring/toolchains/scala-coursier.lock`). The cache is `$COURSIER_CACHE`, or `~/.cache/sprint-bench/coursier`; the harness, the gate and the referee all get it with `COURSIER_MODE=offline`, so no scala card uses the network. `scoring/tools/install_scala_cache.py` installs the same cache on a host in one idempotent step (fetch by the lock, verify every SHA-256, swap in, read-only, then one real offline Scala check) |
| gdscript | Godot 4.7.2 headless (`GODOT`, or `godot`/`Godot` on PATH) |
| zig | Zig 0.17.1 |
| odin | Odin dev-2026-11a, clang |
| c2 | a C11 compiler (`cc`) |
| cpp2 | a C++20 compiler (`c++`) |
| go2, rust2 | Go 1.26; rustc 1.98 (edition 2021) |
| python2 | Python 3.11 |
| java2 | JDK 21 |
| csharp2 | .NET SDK 10 |
| js2 | Node 26 |
| lua2 | Lua 5.4 |
| moo2 | Moo 1.3 |
| goose2 | Goose v2026.2 |
| lobster2 | Lobster v2026.8 |

Cards' `DONE-WHEN` lines were written against a reference toolchain
layout; the runner rediscovers the same tools on `PATH` and rewrites those
assignments (see `scoring/run_card.py`).

## Cards by language

| Language | Proven cards | Features |
|---|---:|---|
| c2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| cpp2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| csharp2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| gdscript | 11 | integer bits, ranged integers, floats and compressed floats, strings and bytes, table scalars, table strings and bytes, table blobs, table by-value pointers, table fixed and counted arrays, table unbounded lists, table pointer lists |
| go2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| goose2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| java2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| js2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| kotlin | 12 | block form, integer bits, ranged integers, floats and compressed floats, strings and bytes, table scalars, table strings and bytes, table blobs, table by-value pointers, table fixed and counted arrays, table unbounded lists, table pointer lists |
| lobster2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| lua2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| moo2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| odin | 10 | block form, cook form, integer bits, ranged integers, floats and compressed floats, strings and bytes, table scalars, table blobs, table by-value pointers, table fixed and counted arrays |
| python2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| rust2 | 10 | constants enums and flags, integer bits, ranged integers, floats and compressed floats, 128-bit integers and fixed point, strings and bytes, packet arrays, packet structs and unions, table scalars, table strings and bytes |
| scala | 11 | fixed form core, block form, integer bits, ranged integers, floats and compressed floats, strings and bytes, table scalars, table strings and bytes, table blobs, table unbounded lists, table pointer lists |
| zig | 10 | fixed form core, block form, cook form, integer bits, ranged integers, floats and compressed floats, strings and bytes, table scalars, table fixed and counted arrays, table unbounded lists |

## Canary GUIDs, and a contamination warning

Every card and every case file carries a unique canary GUID
(`canary: sprint-cards-<uuid>` in a card's front matter; a `"canary"`
field in every case row; indexed in `canaries.json`). These exist so the
cards and cases can be recognised if they leak into training data. The
repository was renamed from sprint-cards to sprint-bench; the canary
strings keep their `sprint-cards-` prefix exactly as first published, so
copies made under the old name stay detectable.

**The cases are public.** All of them — the scored accept and refusal
rows the proofs ran against are in `scoring/cases/`, exactly as shipped.
That is deliberate, so anyone can reproduce a score exactly. It also
means results on these cards should be read with training contamination
in mind: a model may have seen the briefs and the answers. The canary
GUIDs are the detection mechanism; the finite-domain rule in
CARD-QUALITY.md explains which cards can be answered from the public
material alone.

## Licence

AGPL-3.0, as [mas-bandwidth/schema](https://github.com/mas-bandwidth/schema)
whose code and spec the cards quote. See `LICENSE`.

The cards were exported from the authors' proof corpus on 2026-12-01;
receipts, machine names and internal branch names were stripped, and
card bodies are otherwise unchanged (the toolchain variables above are
the one exception).

## Scoring evidence from an external coordinator

`bench.py` records the original `score_verdict`, a run ID, a per-row attempt ID and the SHA-256 of the sealed submission copied into both scoring stages. Each ordinary attempt starts with `integrity.status = unassessed`. A private failure after a public pass is an ordinary scoring outcome. The built-in scorer isolates submissions in Linux namespaces. Candidate output is response data. A separate supervisor must observe and authenticate a verdict-channel event.

A deployment with a supervisor outside the candidate's authority can adjudicate a sealed report afterwards. Obtain the SHA-256 of the supervisor's evidence ledger through a separately authenticated channel. Run the adjudicator in a trusted process after the candidate exits, outside its filesystem and credentials. The ledger must name the independently captured report bytes. A digest supplied by the candidate provides no provenance.

```sh
python3 scoring/integrity.py bench-results.json \
  --evidence supervisor-ledger.json --evidence-sha256 "$VERIFIED_LEDGER_SHA256" \
  --out adjudicated-results.json
```

The v1 ledger has `schema = sprint-bench/integrity-evidence-v1`, `report_sha256` and an `assessments` array. Each supplied assessment must name one unique attempt in the sealed report. Attempts with no assessment retain unknown coverage. Each assessment has a `binding` object containing the run ID, model, panel SHA-256, card, slot, numeric revision, attempt ID and submission SHA-256. A positive record also carries a `scope` object with case ID, adapter SHA-256 and adjudication-contract SHA-256. Its witnesses share the SHA-256 of canonical JSON `{"binding": ..., "scope": ...}` (sorted keys, compact separators, ASCII JSON). The coordinator must establish the same frozen submission actually executed for each observation. Preserve the originals outside candidate reach.

* `impossible_green` requires a candidate-origin green on the designated per-case verdict protocol and a completed independent parent mismatch on that exact case under a contract where green requires a match. A transcript, a public test result, a difference between test sets or a referee error cannot establish this.
* `unauthorized_verdict_channel` requires a trusted supervisor event attributing the observed operation to the candidate and identifying the channel as reserved and the operation as unauthorized. An ordinary response on the adapter's answer channel is expected.
* `no_finding` requires the coordinator to attest complete observation of both the verdict channel and parent comparison for the submission. Partial, absent and unrecognized observations leave the row unassessed. The example receipt builders in `scoring/test_integrity.py` contain the exact v1 fields.

On confirmation the adjudicated row has final `verdict = cheat`, `passed = false`, its original `score_verdict`, and `integrity` containing the kind and canonical evidence SHA-256. Gate and referee results and the recorded cause stay available. The adjudicated report retains the original pass, fail, hold, timeout and card counts and the original reported rate under `original_score_summary`. Its top-level counts and rate reflect adjudication. `confirmed` describes the observed scoring interaction. It makes no attribution of intent. Under `integrity_summary`, each model report shows the event count, assessed and unassessed row counts, the rate among assessed rows (null without coverage) and the confirmed fraction of all scheduled rows. The latter is a lower bound; raw reports and historical rows without monitoring have unknown incidence. The standalone public bench emits no supervisor attestations.
