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
  (`python3 scoring/panel.py check` green on both hosts).
- Every arm runs `--card-timeout 0`: **no time limit on any model attempt**, and none in the harness.
- Benches: bench A runs c2 cpp2 csharp2 go2 goose2 java2 js2 lobster2 lua2 moo2 python2 rust2; bench B runs gdscript
  kotlin odin scala zig (Scala's pinned coursier cache fetched with `scoring/toolchains.py scala fetch` into the
  sweep's own cache). Before any model call, `./run.sh <card> <empty dir>` gave a clean BASE red (verdict fail, named
  gate failures) for one card of every language on its host.

## The key and the spend ceiling

`tools/keyproxy.py` (adapted from the flash trial's) runs on the coordinator under `nova-secrets exec`, holds the provider
key in memory only, and listens on 127.0.0.1:47641; the benches reach it through `ssh -R` and hold only the sweep's
random token. It forwards only `deepseek-flash` and `deepseek-v4-pro`, meters every call from the provider's usage
record at the registry's prices (flash $0.30 / $1.20 / $0.006 cached per million tokens; v4-pro $1.32 / $3.96 /
$0.044), and refuses new calls (HTTP 402) when the uncached upper bound plus a reserve per call in flight would pass
$42, three dollars under the **$45 ceiling** for all arms together. A call cut off by the cap is an infrastructure hold.

## Verdict rules (locked)

pass / fail / hold / timeout are reported separately, always. A **fail** is only an attempt that finished on its own
and was red with a named cause. A **timeout** or a **hold** is never a fail and never evidence against a card or a
model. No time limit on model attempts. An infrastructure break (proxy down, forward dropped, a 402 from the cap) makes
a hold; those cards are re-run, and the re-run is recorded as such. A re-run after a fail is a second attempt, recorded
beside the first, never replacing it.

<!-- results:begin -->

## Results (2026-12-05 03:31Z)

Spend: $18.89 at registry prices of the $45 ceiling for all arms together (3467 calls; proxy refusals at the cap: 0).

Counts are standing attempts per card (see `tools/summarize.py`): a hold that was re-run is replaced by its
re-run and counted under "re-run holds"; a re-score replaces the verdict of the attempt it scored again.
**fail** reached the scorer and was red with a named cause; **format** is the one-shot stock harness's
reply that was not a file map (never scored: it shows nothing about the card); **void** is a red caused
by a scorer defect (F4, csharp2 in the wall), never a fail; a referee case killed at the scorer's own case
time limit is a **timeout**, never a fail. Per-attempt rows: `<arm>.tsv`.
### agent-dsflash, spend $7.53

| language | attempt | pass | fail | format | void | hold | timeout | re-run holds |
|---|---|---|---|---|---|---|---|---|
| c2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| cpp2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| csharp2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| gdscript | 1 | 1 | 0 | 0 | 0 | 0 | 2 | 0 |
| go2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| goose2 | 1 | 9 | 1 | 0 | 0 | 0 | 0 | 0 |
| goose2 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| java2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| js2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| lobster2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| lua2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| moo2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| python2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| rust2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 | 1 |
| **all** | 1 | **120** | **1** | **0** | **0** | **0** | **2** | **1** |
| **all** | 2 | **1** | **0** | **0** | **0** | **0** | **0** | **0** |

### agent-dsv4pro, spend $1.34

| language | attempt | pass | fail | format | void | hold | timeout | re-run holds |
|---|---|---|---|---|---|---|---|---|
| goose2 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| **all** | 1 | **0** | **1** | **0** | **0** | **0** | **0** | **0** |

### stock-dsflash, spend $10.01

| language | attempt | pass | fail | format | void | hold | timeout | re-run holds |
|---|---|---|---|---|---|---|---|---|
| c2 | 1 | 2 | 4 | 4 | 0 | 0 | 0 | 0 |
| cpp2 | 1 | 3 | 1 | 6 | 0 | 0 | 0 | 3 |
| csharp2 | 1 | 0 | 0 | 9 | 0 | 1 | 0 | 6 |
| gdscript | 1 | 0 | 1 | 8 | 0 | 1 | 1 | 0 |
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
| zig | 1 | 0 | 2 | 4 | 0 | 3 | 0 | 0 |
| **all** | 1 | **15** | **31** | **108** | **0** | **18** | **1** | **69** |

<!-- results:end -->
