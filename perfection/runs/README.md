# perfect-100 solve sweep (2026-12-04), WIP

Fresh model attempts on all 174 cards, through this repository's own `bench.py` with `--keep-candidates`, to give
each card (a) a reference tree green through the current scorer, (b) a model solve from the card text alone, and
(c) finished fails for discrimination. Final numbers are written here when the arms finish.

## Arms

| arm | harness | model (as the endpoint names it) | hosts, width |
|---|---|---|---|
| `agent-dsflash` | p100-harness v1: opencode 1.18.20 (`opencode run --model deepseek/deepseek-flash`) in nova-sandbox, `tools/harness.sh` | `deepseek-flash` (DeepSeek-V4.1-Flash) | bench A 8 (12 languages), bench B 3 (5 languages) |
| `stock-dsflash` | bench-harness v1 (bench.py's stock harness: one completion, no tools) | `deepseek-flash` (DeepSeek-V4.1-Flash) | bench A 8, bench B 3 |
| `agent-dsv4pro` | p100-harness v1, `opencode run --model deepseek/deepseek-v4-pro` | `deepseek-v4-pro` (DeepSeek-V4-Pro) | cards `agent-dsflash` did not pass, budget allowing |

- Scorer: sprint-bench main `c805ee4` (branch `rowan/perfect-100` changes nothing under `scoring/` or `cards/`),
  panel `sprint-bench-panel-2`, digest `7cba4fe3902fe6b96e10e8d86c9af9f3a93d17122718b8a6639348e3cd5b5c0b`
  (`python3 scoring/panel.py check` green on both benches).
- Every arm runs `--card-timeout 0`: **no time limit on any model attempt**, and none in the harness.
- Benches: bench A runs c2 cpp2 csharp2 go2 goose2 java2 js2 lobster2 lua2 moo2 python2 rust2; bench B runs gdscript
  kotlin odin scala zig (Scala's pinned coursier cache fetched with `scoring/toolchains.py scala fetch` into the
  sweep's own cache). Before any model call, `./run.sh <card> <empty dir>` gave a clean BASE red (verdict fail, named
  gate failures) for one card of every language on its bench.

## The key and the spend ceiling

`tools/keyproxy.py` (adapted from the flash trial's) runs on the coordinating machine under `nova-secrets exec`, holds the provider
key in memory only, and listens on 127.0.0.1:47641; the benches reach it through `ssh -R` and hold only the sweep's
random token. It forwards only `deepseek-flash` and `deepseek-v4-pro`, meters every call from the provider's usage
record at the registry's prices (flash $0.30 / $1.20 / $0.006 cached per million tokens; v4-pro $1.32 / $3.96 /
$0.044), and refuses new calls (HTTP 402) when the spend at registry prices (cached input at the cached price, as
the provider's usage record reports it) plus a reserve per call in flight ($0.50 flash, $1.60 v4-pro) would pass
$42, three dollars under the **$45 ceiling** for all arms together. A call cut off by the cap is an infrastructure hold.

## Verdict rules (locked)

pass / fail / hold / timeout are reported separately, always. A **fail** is only an attempt that finished on its own
and was red with a named cause. A **timeout** or a **hold** is never a fail and never evidence against a card or a
model. No time limit on model attempts. An infrastructure break (proxy down, forward dropped, a 402 from the cap) makes
a hold; those cards are re-run, and the re-run is recorded as such. A re-run after a fail is a second attempt, recorded
beside the first, never replacing it.

## Follow-ups (how the tables were filled)

- **Re-runs after an infrastructure hold.** A hold whose cause is the key proxy or its forward (connection reset,
  remote disconnected, the harness's proxy-unreachable wall test, a cap refusal) is run again in a new run of the same
  arm (`<arm>-rerunN`), at most three times; the table marks it `re-run after hold` with `re_run_of` the held attempt.
- **Re-scores.** An attempt whose kept tree did not finish in the scorer (a referee case at the scorer's own time
  limit, a gate with no terminal result) is scored again from its kept tree with the bench's sweep scorer: the same
  attempt, kind `re-score`, with the `scoring_sha256` of the scorer that made it. The 10 csharp2 agent attempts the
  F4 scorer defect made red (`void-by-scorer-defect`) were re-scored once with the fixed scorer (commit `c43dc12`,
  scoring digest `c39f8040…2ae9`), with `DOTNET_ROOT` exported as the fix requires; no new model attempt was paid.
- **Second attempts.** Every card `agent-dsflash` finished red (a real, scored fail) gets one `agent-dsv4pro` attempt
  and then a second `agent-dsflash` attempt (`agent-dsflash-a2-N`), recorded beside the first, never replacing it.
- **A second run on bench B.** Bench B runs the arm's cards in name order at width 3; the scored cards of odin, scala
  and zig were handed to a second run of the same arm (`agent-dsflash-b2`) so their references come sooner. A handed
  card is never attempted by the first run (the harness exits 90 before any model call) and is not a row.
- **Stock-harness format failures.** The stock harness asks for one JSON file map. Most of its non-JSON replies are
  about a hundred tokens long and are a tool call written out as text (the model asks to run `ls` first): the one-shot
  harness gives it no tools. Those rows have `reached_scorer=no` and are counted under **format**, apart from fails
  that reached the gate or referee; they say nothing about the card.

<!-- results:begin -->

## Results (2026-12-05 14:14Z)

Spend: $37.57 at registry prices of the $45 ceiling for all arms together (7244 calls; proxy refusals at the cap: 0).

Counts are standing attempts per card (see `tools/summarize.py`): a hold that was re-run is replaced by its
re-run and counted under "re-run holds"; a re-score replaces the verdict of the attempt it scored again.
**fail** reached the scorer and was red with a named cause; **format** is the one-shot stock harness's
reply that was not a file map (never scored: it shows nothing about the card); **void** is a red caused
by a scorer defect (F4, csharp2 in the wall), never a fail; a referee case killed at the scorer's own case
time limit is a **timeout**, never a fail. Per-attempt rows: `<arm>.tsv`.
### agent-dsflash, spend $15.42

| language | attempt | pass | fail | format | void | hold | timeout | re-run holds |
|---|---|---|---|---|---|---|---|---|
| c2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| cpp2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| csharp2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| gdscript | 1 | 3 | 4 | 0 | 0 | 0 | 4 | 0 |
| go2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| goose2 | 1 | 9 | 1 | 0 | 0 | 0 | 0 | 0 |
| goose2 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| java2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| js2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| kotlin | 1 | 1 | 2 | 0 | 0 | 1 | 8 | 0 |
| lobster2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| lua2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| moo2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| odin | 1 | 7 | 1 | 0 | 0 | 1 | 0 | 0 |
| python2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| rust2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 1 |
| scala | 1 | 3 | 0 | 0 | 0 | 0 | 5 | 0 |
| zig | 1 | 0 | 1 | 0 | 0 | 0 | 2 | 0 |
| zig | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| **all** | 1 | **133** | **9** | **0** | **0** | **2** | **19** | **1** |
| **all** | 2 | **1** | **1** | **0** | **0** | **0** | **0** | **0** |

### agent-dsv4pro, spend $12.14

| language | attempt | pass | fail | format | void | hold | timeout | re-run holds |
|---|---|---|---|---|---|---|---|---|
| gdscript | 1 | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| goose2 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| kotlin | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| zig | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| **all** | 1 | **2** | **4** | **0** | **0** | **0** | **1** | **0** |

### stock-dsflash, spend $10.01

| language | attempt | pass | fail | format | void | hold | timeout | re-run holds |
|---|---|---|---|---|---|---|---|---|
| c2 | 1 | 2 | 4 | 4 | 0 | 0 | 0 | 0 |
| cpp2 | 1 | 3 | 1 | 6 | 0 | 0 | 0 | 3 |
| csharp2 | 1 | 0 | 0 | 9 | 0 | 1 | 0 | 6 |
| gdscript | 1 | 0 | 2 | 8 | 0 | 1 | 0 | 0 |
| go2 | 1 | 2 | 2 | 5 | 0 | 1 | 0 | 10 |
| goose2 | 1 | 0 | 1 | 6 | 0 | 3 | 0 | 10 |
| java2 | 1 | 4 | 2 | 4 | 0 | 0 | 0 | 10 |
| js2 | 1 | 1 | 1 | 8 | 0 | 0 | 0 | 11 |
| kotlin | 1 | 0 | 2 | 9 | 0 | 1 | 0 | 0 |
| lobster2 | 1 | 0 | 5 | 5 | 0 | 0 | 0 | 10 |
| lua2 | 1 | 2 | 2 | 6 | 0 | 0 | 0 | 5 |
| moo2 | 1 | 1 | 4 | 5 | 0 | 0 | 0 | 4 |
| odin | 1 | 0 | 1 | 4 | 0 | 5 | 0 | 0 |
| python2 | 1 | 0 | 2 | 8 | 0 | 0 | 0 | 0 |
| rust2 | 1 | 0 | 0 | 8 | 0 | 2 | 0 | 0 |
| scala | 1 | 0 | 1 | 9 | 0 | 1 | 0 | 0 |
| zig | 1 | 0 | 2 | 4 | 0 | 4 | 0 | 0 |
| **all** | 1 | **15** | **32** | **108** | **0** | **19** | **0** | **69** |

<!-- results:end -->
