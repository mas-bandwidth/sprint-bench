---
name: ifeval
benchmark_version: IFEval (Zhou et al., 2023; arXiv:2311.07911)
harness_version: benchmarks/run.py; EleutherAI lm-evaluation-harness task `ifeval`
dataset_sources:
  - url: https://huggingface.co/datasets/google/IFEval/resolve/966cd89545d6b6acfd7638bc708b98261ca58e84/ifeval_input_data.jsonl
    revision: 966cd89545d6b6acfd7638bc708b98261ca58e84
    sha256: 6a85310ca8ce15eff755aa08a3a4ff931c7e273e7515ebb3c492ea85fd8288f2
    bytes: 207111
    redistribution: download-only
dataset_license: Apache-2.0 (dataset card, google/IFEval)
split: test (the only split; 541 prompts / 834 atomic instructions)
items: 541
metric: prompt-level strict accuracy (primary); instruction-level strict, prompt-level loose, instruction-level loose also reported
canary: sprint-cards-9a55c8da-1470-4018-b370-9ab62d4c8dcf
---

# IFEval

Instruction-Following Eval (IFEval) measures whether a model's reply
obeys verifiable instructions attached to a prompt: "write in more than
400 words", "mention the keyword AI at least 3 times", "wrap your entire
response in double quotation marks", and 22 other instruction types. It
is 541 prompts (834 atomic constraints across 25 classes), each with one
to three instructions whose satisfaction can be checked mechanically,
which is what makes it useful here: no judge model, no taste.

## Dataset: fetch and verify, never copy

The dataset is downloaded, never committed to this repository:

```sh
curl -sL -o ifeval_input_data.jsonl \
  https://huggingface.co/datasets/google/IFEval/resolve/966cd89545d6b6acfd7638bc708b98261ca58e84/ifeval_input_data.jsonl
echo "6a85310ca8ce15eff755aa08a3a4ff931c7e273e7515ebb3c492ea85fd8288f2  ifeval_input_data.jsonl" | sha256sum -c -
```

A hash mismatch stops the run. The dataset is Apache-2.0; this card
still treats it as download-only, like every dataset in this tree.
*(We pin `google/IFEval@966cd89545d6` for exact parity with
`lm-evaluation-harness` `ifeval`; upstream `google-research` commit
`26d8ccdab6fec61b5c83ad6327ea8bda9e580288` differs only on prompt
`key=2785`, editing `"one placeholder"` to `"3 placeholders"`.)*

Each row is one JSON object: `key`, `prompt`, `instruction_id_list`,
and `kwargs` (one argument dictionary per instruction, in order).

## Prompt template (exact)

One user message per row. No system message. The message content is the
row's `prompt`, byte for byte:

```
{{prompt}}
```

Sampling for scored runs: greedy (temperature 0). A run that samples
says so in its output and is not comparable to greedy runs.

## Answer extraction (exact)

None. The scorer reads the model's whole reply text exactly as
returned. An empty reply scores as following no instructions.

## Scoring rule (exact)

For each row, each instruction in `instruction_id_list` is checked with
the official checker for that instruction type (the
`instruction_following_eval` checkers from google-research, as vendored
by lm-evaluation-harness's `ifeval` task; loose checking additionally
tries the 8 official normalizations of the reply: crossing
`{all lines, drop first line, drop last line, drop both}` with
`{keep '*', strip all '*'}`). Four accuracies, each a fraction in [0, 1]:

- **prompt-level strict** (`prompt_level_strict_acc`): rows whose every instruction passes, strict.
- **instruction-level strict** (`inst_level_strict_acc`): individual instructions passed, strict.
- **prompt-level loose** (`prompt_level_loose_acc`): rows whose every instruction passes under any
  loose normalization.
- **instruction-level loose** (`inst_level_loose_acc`): individual instructions passed, loose.

The card's headline metric is **prompt-level strict accuracy**. All
four are printed. A checker that errors on an input counts that
instruction as failed, never as passed.

## Run commands

### 1. Standalone runner (`benchmarks/run.py`; `pip install langdetect` for `language:response_language`)

Verify pinned JSONL SHA-256 only:

```sh
python3 benchmarks/run.py ifeval --verify-only
```

Against any OpenAI-style endpoint (`/v1/chat/completions`):

```sh
python3 benchmarks/run.py ifeval --api openai \
  --base-url "$BASE_URL" --api-key-env OPENAI_API_KEY --model "$MODEL" --width 8
```

Against any Anthropic-style endpoint (`/v1/messages`):

```sh
python3 benchmarks/run.py ifeval --api anthropic \
  --base-url "$BASE_URL" --api-key-env ANTHROPIC_API_KEY --model "$MODEL" --width 8
```

*(Flag form `--benchmark ifeval` is also accepted.)* Add `--limit N` for
a slice (the first N rows; a slice proves the card, it is not a
benchmark score). A full run prints the four accuracies and writes the
per-row results beside the dataset cache.

### 2. EleutherAI `lm-evaluation-harness` (`pip install "lm-eval[api,ifeval]"`)

```sh
# OpenAI-style (/v1/chat/completions):
OPENAI_API_KEY="${OPENAI_API_KEY:-EMPTY}" lm_eval \
  --model local-chat-completions \
  --model_args "model=$MODEL,base_url=${BASE_URL%/v1}/v1/chat/completions,num_concurrent=8,max_retries=3,tokenized_requests=False" \
  --tasks ifeval \
  --apply_chat_template \
  --gen_kwargs "temperature=0.0,max_gen_toks=4096"

# Anthropic-style (/v1/messages):
ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" lm_eval \
  --model anthropic-chat-completions \
  --model_args "model=$MODEL,base_url=${BASE_URL%/v1},max_tokens=4096,temperature=0.0" \
  --tasks ifeval \
  --apply_chat_template
```

## DONE-WHEN

A run of the full 541 rows against an endpoint prints four accuracies
with `prompt-level strict` present, and a `--limit 10` run scores the
same rows the same way when repeated (greedy).

canary: sprint-cards-9a55c8da-1470-4018-b370-9ab62d4c8dcf
