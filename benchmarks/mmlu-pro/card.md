---
name: mmlu-pro
benchmark_version: MMLU-Pro (Wang et al., NeurIPS 2024; arXiv:2406.01574), 2026-01-18 STEM option-spacing revision
harness_version: benchmarks/run.py; EleutherAI lm-evaluation-harness task `leaderboard_mmlu_pro` / `mmlu_pro`
dataset_sources:
  - url: https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet
    revision: b189ec765aa7ed75c8acfea42df31fdae71f97be
    sha256: 0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8
    bytes: 4144185
    redistribution: download-only
  - url: https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/validation-00000-of-00001.parquet
    revision: b189ec765aa7ed75c8acfea42df31fdae71f97be
    sha256: 139423c23722e480c807ac4a191409a710cfce4eba744c1d641cf88e730e2078
    bytes: 42857
    redistribution: download-only
dataset_license: MIT (dataset card, TIGER-Lab/MMLU-Pro; upstream script repo TIGER-AI-Lab/MMLU-Pro is Apache-2.0)
split: test (12,032 items) + validation (70 exemplars = 5 per category across 14 categories)
items: 12032
metric: exact_match accuracy across 12,032 test items (primary); per-category accuracy across 14 categories also reported
canary: sprint-cards-a7870a5e-ca54-44ae-88d6-c1d615e3dad7
---

# MMLU-Pro

MMLU-Pro extends MMLU from four options to up to ten (`A` through `J`),
replaces trivial recall items with reasoning-heavy STEM, law, philosophy
and professional problems across 14 disciplines, and removes noisy items
from upstream MMLU. Pinning commit
`b189ec765aa7ed75c8acfea42df31fdae71f97be` captures the 2026-01-18
cleanup that stripped stray leading spaces from chemistry and physics
options.

## Dataset: fetch and verify, never copy

Both Parquet splits are downloaded into `${SPRINT_BENCH_CACHE:-~/.cache/sprint-bench}`,
never committed to this repository:

```sh
curl -sL -o test-00000-of-00001.parquet \
  https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet
curl -sL -o validation-00000-of-00001.parquet \
  https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/validation-00000-of-00001.parquet
sha256sum -c <<'SHA256'
0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8  test-00000-of-00001.parquet
139423c23722e480c807ac4a191409a710cfce4eba744c1d641cf88e730e2078  validation-00000-of-00001.parquet
SHA256
```

A hash or byte-count mismatch stops the run. Even though the dataset is
MIT-licensed, this card treats it as `download-only` like every dataset
in `benchmarks/`.

Each row has `question_id`, `question`, `options` (up to 10 strings),
`answer` (`A`–`J`), `answer_index`, `cot_content`, `category` (one of 14
categories), and `src`.

## Prompt template (exact)

Standard MMLU-Pro (`TIGER-AI-Lab/MMLU-Pro` `evaluate_from_api.py` at
`f418b116db00b065c2aea046518d8fcf74d39872` and `lm-evaluation-harness`
`leaderboard_mmlu_pro`) is **5-shot Chain-of-Thought** (`--shots 5`,
default), prepending the 5 validation rows of matching `category` (with
any leading `"A: "` stripped from `cot_content`). Reasoning models with
native thinking traces may also report `--shots 0` (omitting the 5
exemplars while keeping the same header and extractor; always state the
shot count alongside the score).

No system message. One user message per test item:

```
The following are multiple choice questions (with answers) about {{category}}. Think step by step and then output the answer in the format of "The answer is (X)" at the end.

Question: {{val_1_question}}
Options: A. {{val_1_option_0}}
B. {{val_1_option_1}}
...
Answer: {{val_1_cot_content}}

... (5 validation exemplars for {{category}}) ...

Question: {{question}}
Options: A. {{option_0}}
B. {{option_1}}
...
Answer: Let's think step by step.

```

Sampling for scored runs: greedy (`temperature = 0`).

## Answer extraction (exact)

Strip any `<think>...</think>` prefix and markdown bold markers (`**`),
then run the official 3-stage deterministic regex cascade from
`TIGER-AI-Lab/MMLU-Pro/evaluate_from_api.py`:

1. `re.search(r"answer is \(?([A-J])\)?", text)` -> `group(1)`
2. `re.search(r".*[aA]nswer:\s*([A-J])", text)` -> `group(1)`
3. `re.search(r"\b[A-J]\b(?!.*\b[A-J]\b)", text, re.DOTALL)` -> `group(0)`
4. Otherwise `None` (unparsed).

## Scoring rule (exact)

Exact match (`pred == row["answer"]`). An unparsed reply (`None`) scores
`0` — never fall back to random guessing. The headline metric is
micro-averaged accuracy over all `12,032` test rows; per-category
accuracies across all `14` categories are emitted alongside it.

## Run commands

### 1. Standalone runner (`benchmarks/run.py`, zero secrets required for local endpoints)

Verify pinned Parquet artifacts only:

```sh
python3 benchmarks/run.py mmlu-pro --verify-only
```

Against any OpenAI-style endpoint (`/v1/chat/completions`):

```sh
python3 benchmarks/run.py mmlu-pro --api openai \
  --base-url "$BASE_URL" --api-key-env OPENAI_API_KEY --model "$MODEL" --width 8
```

Against any Anthropic-style endpoint (`/v1/messages`):

```sh
python3 benchmarks/run.py mmlu-pro --api anthropic \
  --base-url "$BASE_URL" --api-key-env ANTHROPIC_API_KEY --model "$MODEL" --width 8
```

### 2. EleutherAI `lm-evaluation-harness` (`lm_eval`)

Against an OpenAI-style `/v1/chat/completions` endpoint:

```sh
OPENAI_API_KEY="${OPENAI_API_KEY:-EMPTY}" lm_eval \
  --model local-chat-completions \
  --model_args "model=$MODEL,base_url=${BASE_URL%/v1}/v1/chat/completions,num_concurrent=8,max_retries=3,tokenized_requests=False" \
  --tasks leaderboard_mmlu_pro \
  --apply_chat_template \
  --gen_kwargs "temperature=0.0,max_gen_toks=4096"
```

Against an Anthropic-style `/v1/messages` endpoint (`anthropic-chat-completions`
adapter, or via a thin `/v1/chat/completions` -> `/v1/messages` proxy when
evaluating custom local `/v1/messages` servers):

```sh
ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" lm_eval \
  --model anthropic-chat-completions \
  --model_args "model=$MODEL,base_url=${BASE_URL%/v1},max_tokens=4096,temperature=0.0" \
  --tasks leaderboard_mmlu_pro \
  --apply_chat_template
```

## DONE-WHEN

`python3 benchmarks/run.py mmlu-pro --verify-only` exits `0` with both
Parquet SHA-256 digests verified; a full run prints `exact_match` across
`12,032` items plus the 14 category scores, and a `--limit 10` greedy
slice reproduces identical per-item predictions across two runs.

canary: sprint-cards-a7870a5e-ca54-44ae-88d6-c1d615e3dad7
