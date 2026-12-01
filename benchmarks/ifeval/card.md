---
name: ifeval
benchmark_version: IFEval (Zhou et al., 2023; arXiv:2311.07911)
harness_version: benchmarks/run.py (lm-evaluation-harness, pinned there); task `ifeval`
dataset_sources:
  - url: https://huggingface.co/datasets/google/IFEval/resolve/966cd89545d6b6acfd7638bc708b98261ca58e84/ifeval_input_data.jsonl
    sha256: 6a85310ca8ce15eff755aa08a3a4ff931c7e273e7515ebb3c492ea85fd8288f2
    redistribution: download-only
dataset_license: Apache-2.0 (dataset card, google/IFEval)
split: test (the only split)
items: 541
metric: prompt-level strict accuracy (primary); instruction-level strict, prompt-level loose, instruction-level loose also reported
canary: sprint-cards-9a55c8da-1470-4018-b370-9ab62d4c8dcf
---

# IFEval

Instruction-Following Eval (IFEval) measures whether a model's reply
obeys verifiable instructions attached to a prompt: "write in more than
400 words", "mention the keyword AI at least 3 times", "wrap your entire
response in double quotation marks", and 22 other instruction types. It
is 541 prompts, each with one to three instructions whose satisfaction
can be checked mechanically, which is what makes it useful here: no
judge model, no taste.

## Dataset: fetch and verify, never copy

The dataset is downloaded, never committed to this repository:

```sh
curl -sL -o ifeval_input_data.jsonl \
  https://huggingface.co/datasets/google/IFEval/resolve/966cd89545d6b6acfd7638bc708b98261ca58e84/ifeval_input_data.jsonl
echo "6a85310ca8ce15eff755aa08a3a4ff931c7e273e7515ebb3c492ea85fd8288f2  ifeval_input_data.jsonl" | sha256sum -c -
```

A hash mismatch stops the run. The dataset is Apache-2.0; this card
still treats it as download-only, like every dataset in this tree.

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
tries the official normalizations of the reply: removing markdown
emphasis, stripping a first/last line wrapper, and the other transforms
in the official `instructions_registry` loose path). Four accuracies,
each a fraction in [0, 1]:

- **prompt-level strict**: rows whose every instruction passes, strict.
- **instruction-level strict**: individual instructions passed, strict.
- **prompt-level loose**: rows whose every instruction passes under any
  loose normalization.
- **instruction-level loose**: individual instructions passed, loose.

The card's headline metric is **prompt-level strict accuracy**. All
four are printed. A checker that errors on an input counts that
instruction as failed, never as passed.

## Run commands

Against any OpenAI-style endpoint (`/v1/chat/completions`):

```sh
python3 benchmarks/run.py --benchmark ifeval --api openai \
  --base-url "$BASE_URL" --api-key-env OPENAI_API_KEY --model "$MODEL"
```

Against any Anthropic-style endpoint (`/v1/messages`):

```sh
python3 benchmarks/run.py --benchmark ifeval --api anthropic \
  --base-url "$BASE_URL" --api-key-env ANTHROPIC_API_KEY --model "$MODEL"
```

Add `--limit N` for a slice (the first N rows; a slice proves the card,
it is not a benchmark score). A full run prints the four accuracies and
writes the per-row results beside the dataset cache.

## DONE-WHEN

A run of the full 541 rows against an endpoint prints four accuracies
with `prompt-level strict` present, and a `--limit 10` run scores the
same rows the same way when repeated (greedy).

canary: sprint-cards-9a55c8da-1470-4018-b370-9ab62d4c8dcf
