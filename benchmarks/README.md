# benchmarks/

Standard public LLM benchmark cards sitting beside `cards/`, packaged in
the same spirit: one self-contained `card.md` per benchmark, immutable
pinned dataset URLs verified by `SHA-256` before a single row is read,
exact prompt templates and deterministic scorers, and a unique
`sprint-cards-<uuid>` canary GUID indexed in `../canaries.json`.

## Download, never copy

Benchmark datasets carry heterogeneous licences and anti-contamination
rules: `MIT` (`MMLU-Pro`), `Apache-2.0` (`IFEval`), `CC-BY-4.0` with an
explicit author request never to republish plaintext online (`GPQA`),
`CC-BY-NC-SA-4.0` / Mathematical Association of America competition
copyright (`AIME`), and Creative Commons / contest platform terms
(`LiveCodeBench`). Zero dataset rows live in this repository. Every run
downloads directly into `${SPRINT_BENCH_CACHE:-~/.cache/sprint-bench}/benchmarks`
and halts on any byte-length or `SHA-256` mismatch.

## Cards

| Card | Pinned Source & Revision | Split & Items | Dataset Licence (`download-only`) | Headline Metric |
|---|---|---:|---|---|
| [`mmlu-pro/card.md`](mmlu-pro/card.md) | `TIGER-Lab/MMLU-Pro` (`b189ec765aa7`) | `test` (`12,032`) + `validation` (`70`) | `MIT` | `exact_match` |
| [`gpqa-diamond/card.md`](gpqa-diamond/card.md) | `idavidrein/gpqa` (`56686c06f5e1` / HF `83022cefff93`) | `diamond` (`198`) | `CC-BY-4.0` (no plaintext republication) | `accuracy` |
| [`aime/card.md`](aime/card.md) | `MathArena/aime_2025` (`c94da77eb22b`) + `HuggingFaceH4/aime_2024` (`2fe88a2f1091`) | `2025` (`30`) + `2024` (`30`) = `60` | `CC-BY-NC-SA-4.0` / MAA copyright | `exact_match` |
| [`ifeval/card.md`](ifeval/card.md) | `google/IFEval` (`966cd89545d6`) | `test` (`541`) | `Apache-2.0` | `prompt-level strict` |
| [`livecodebench/card.md`](livecodebench/card.md) | `livecodebench/code_generation_lite` (`0fe84c3912ea`), runner `28fef95ea8c9` | `test` (`release_v6`, `1,055`) | `CC` (dataset card); runner `MIT`; contest `(c)` | `pass@1` |

## Running a benchmark card

`benchmarks/run.py` uses the same endpoint flags as `./bench` and accepts
the benchmark name either positionally (`run.py gpqa-diamond`) or via
`--benchmark` (`run.py --benchmark ifeval`):
`--api openai` posts to `<base-url>/v1/chat/completions`, and
`--api anthropic` posts to `<base-url>/v1/messages` (`--base-url`
accepts URLs with or without `/v1`; when the variable named by
`--api-key-env` is unset, no auth header is sent, suiting local
endpoints). Pass `--limit N` for a deterministic proof slice, or
`--subset` (`2025|2024|all` on `aime`; `v6` / `test6.jsonl` on
`livecodebench` to fetch only the `v6` increment). `mmlu-pro`,
`gpqa-diamond`, and `aime` also include equivalent EleutherAI
`lm-evaluation-harness` (`lm_eval`) invocations.

```sh
# Verify card front matter, canary GUIDs, and pinned upstream SHA-256 digests:
python3 benchmarks/run.py --check-cards
python3 benchmarks/run.py gpqa-diamond --verify-only

# Run against any OpenAI-style (/v1/chat/completions) endpoint:
python3 benchmarks/run.py --benchmark ifeval --api openai \
  --base-url https://your-endpoint --api-key-env OPENAI_API_KEY --model your-model --width 8

# Run against any Anthropic-style (/v1/messages) endpoint:
python3 benchmarks/run.py gpqa-diamond --api anthropic \
  --base-url https://your-endpoint --api-key-env ANTHROPIC_API_KEY --model your-model --width 8
```

## Optional packages and sandboxing

- Python 3.11+ standard library covers HTTP, `SHA-256` verification,
  `gpqa-diamond` (`zipfile`/`csv`), `livecodebench` (`json`/`zlib`/`pickle`),
  and all regex / `\boxed{}` / subprocess scorers.
- Optional packages: `pyarrow` (for Parquet files in `mmlu-pro` and
  `aime`) and `langdetect` (for `language:response_language` in
  `ifeval`).
- **No sandbox**: `livecodebench` executes model-generated Python
  programs as the current user. Run it inside an isolated container or
  VM, just as `./bench` and `./run.sh` advise for schema cards.
