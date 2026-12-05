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
