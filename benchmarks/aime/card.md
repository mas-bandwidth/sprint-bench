---
name: aime
benchmark_version: AIME 2024 & AIME 2025 (I & II, 30 problems per year = 60 problems)
harness_version: benchmarks/run.py; EleutherAI lm-evaluation-harness tasks `aime24,aime25`
dataset_sources:
  - url: https://huggingface.co/datasets/MathArena/aime_2025/resolve/c94da77eb22bbd6439e62a323bec18493a421302/data/train-00000-of-00001.parquet
    revision: c94da77eb22bbd6439e62a323bec18493a421302
    sha256: 9f9066ff48ad2e31f9bf1b1ac6d5e80693195f987985f2859f89dd25ffa51c2d
    bytes: 14313
    redistribution: download-only
  - url: https://huggingface.co/datasets/HuggingFaceH4/aime_2024/resolve/2fe88a2f1091d5048c0f36abc874fb997b3dd99a/data/train-00000-of-00001.parquet
    revision: 2fe88a2f1091d5048c0f36abc874fb997b3dd99a
    sha256: 26139847601a5037c237d5928b195e7260ca8074cf4f264b794af42847f79ccf
    bytes: 81670
    redistribution: download-only
dataset_license: "CC-BY-NC-SA-4.0 (MathArena/aime_2025 packaging); competition problems (c) Mathematical Association of America (MAA)"
split: 2025 (30 problems) + 2024 (30 problems), selectable via --subset 2025|2024|all
items: 60
metric: exact_match integer accuracy in [0, 999] (overall and per-year 2025 / 2024)
canary: sprint-cards-9ebb1f16-0ab2-4a74-b231-6ca707324d8f
---

# AIME (2024 & 2025)

The American Invitational Mathematics Examination (AIME I and AIME II)
comprises two 15-problem olympiad-qualifier papers per year where every
answer is an integer between `0` and `999` inclusive. This card pins
both **AIME 2025** (`30` problems, `MathArena/aime_2025`) and
**AIME 2024** (`30` problems, `HuggingFaceH4/aime_2024`), reporting
each year individually alongside the 60-problem combined score.

## Dataset: fetch and verify, never copy

`MathArena/aime_2025` is packaged under `CC-BY-NC-SA-4.0`, and the
underlying AIME problems are copyright Mathematical Association of
America (MAA), which restricts republication. Neither licence permits
redistribution inside an `AGPL-3.0` repository, so AIME problems must
never be copied here — only fetched and verified locally:

```sh
curl -sL -o aime_2025-train-00000-of-00001.parquet \
  https://huggingface.co/datasets/MathArena/aime_2025/resolve/c94da77eb22bbd6439e62a323bec18493a421302/data/train-00000-of-00001.parquet
curl -sL -o aime_2024-train-00000-of-00001.parquet \
  https://huggingface.co/datasets/HuggingFaceH4/aime_2024/resolve/2fe88a2f1091d5048c0f36abc874fb997b3dd99a/data/train-00000-of-00001.parquet
sha256sum -c <<'SHA256'
9f9066ff48ad2e31f9bf1b1ac6d5e80693195f987985f2859f89dd25ffa51c2d  aime_2025-train-00000-of-00001.parquet
26139847601a5037c237d5928b195e7260ca8074cf4f264b794af42847f79ccf  aime_2024-train-00000-of-00001.parquet
SHA256
```

*(Note on alternate mirrors: `opencompass/AIME2025` at
`a6ad95f611d72cf628a80b58bd0432ef6638f958` stores II-#5's answer as
`"336^\\circ"`, whereas `MathArena/aime_2025` stores clean `int64`
values; `HuggingFaceH4/aime_2024` stores zero-padded 3-digit strings
such as `'025'`.)*

## Prompt template (exact)

No system message. One user message per problem:

```
Solve the following math problem step by step. Put your final integer answer (between 0 and 999 inclusive) inside \boxed{}.

{{problem}}
```

Sampling for scored runs: greedy (`temperature = 0`), or `avg@N` via
`--repeats N` when reporting multi-sample variance reduction (always
declare `repeats` and `temperature` with the score).

## Answer extraction (exact)

1. Strip any `<think>...</think>` prefix.
2. Extract the **last** balanced `\boxed{...}` (or `\fbox{...}`) span
   using brace-depth matching so nested wrappers like `\boxed{\text{025}}`
   remain intact; if absent, fall back to the last match of
   `(?i)answer\s*(?:is|:)\s*\$?(-?\d+)\$?`.
3. Unwrap `\text{...}`, `\mathrm{...}`, `\mathbf{...}`, `\textbf{...}`,
   strip commas, spaces, `$`, and trailing `^\circ`.
4. Accept iff `re.fullmatch(r"-?\d+", cleaned)` and `0 <= int(cleaned) <= 999`.

## Scoring rule (exact)

Exact integer equality: `pred_int == int(str(gold_answer).strip())`
(so both `\boxed{25}` and `\boxed{025}` match `'025'`). Unparsed or
out-of-range outputs score `0`. Reports `2025` (`30` items), `2024`
(`30` items), and combined `60`-item `exact_match`.

## Run commands

### 1. Standalone runner (`benchmarks/run.py`)

Verify pinned Parquet SHA-256 digests only:

```sh
python3 benchmarks/run.py aime --verify-only
```

Against any OpenAI-style endpoint (`/v1/chat/completions`):

```sh
python3 benchmarks/run.py aime --subset all --api openai \
  --base-url "$BASE_URL" --api-key-env OPENAI_API_KEY --model "$MODEL" --width 8 --max-tokens 16384
```

Against any Anthropic-style endpoint (`/v1/messages`):

```sh
python3 benchmarks/run.py aime --subset all --api anthropic \
  --base-url "$BASE_URL" --api-key-env ANTHROPIC_API_KEY --model "$MODEL" --width 8 --max-tokens 16384
```

### 2. EleutherAI `lm-evaluation-harness` (`lm_eval`)

`lm-eval` (`>= 0.4.8`, `pip install "lm-eval[api,math]"`) provides
`aime24` and `aime25`:

```sh
# OpenAI-style (/v1/chat/completions):
OPENAI_API_KEY="${OPENAI_API_KEY:-EMPTY}" lm_eval \
  --model local-chat-completions \
  --model_args "model=$MODEL,base_url=${BASE_URL%/v1}/v1/chat/completions,num_concurrent=8,max_retries=3,tokenized_requests=False" \
  --tasks aime24,aime25 \
  --apply_chat_template \
  --gen_kwargs "temperature=0.0,max_gen_toks=16384"

# Anthropic-style (/v1/messages):
ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" lm_eval \
  --model anthropic-chat-completions \
  --model_args "model=$MODEL,base_url=${BASE_URL%/v1},max_tokens=16384,temperature=0.0" \
  --tasks aime24,aime25 \
  --apply_chat_template
```

## DONE-WHEN

`python3 benchmarks/run.py aime --verify-only` verifies both SHA-256
digests; a full run prints `2025`, `2024`, and combined `exact_match`,
and a `--limit 10` greedy slice scores identically across repeated runs.

canary: sprint-cards-9ebb1f16-0ab2-4a74-b231-6ca707324d8f
