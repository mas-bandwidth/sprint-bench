---
name: livecodebench
benchmark_version: LiveCodeBench code generation, release_v6 (lite), cumulative May 2023 - April 2025
harness_version: benchmarks/run.py driving the official LiveCodeBench protocol (LiveCodeBench@28fef95ea8c9)
dataset_sources:
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test.jsonl
    revision: 0fe84c3912ea0c4d4a78037083943e8f0c4dd505
    sha256: 2bd02b38beb48e8c46b5b9987095d999ff38cd8efc255ea5d58974317c48f63f
    bytes: 1252609773
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test2.jsonl
    revision: 0fe84c3912ea0c4d4a78037083943e8f0c4dd505
    sha256: 095df7c5daf15f882c51a9deb84085cff1e073495a5dbcf95015a564d485f3a3
    bytes: 713377060
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test3.jsonl
    revision: 0fe84c3912ea0c4d4a78037083943e8f0c4dd505
    sha256: 28ed26cc83363ce3f1fe2d5fad9f8393077beb1907b167a31bd3b32f80801b79
    bytes: 623360766
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test4.jsonl
    revision: 0fe84c3912ea0c4d4a78037083943e8f0c4dd505
    sha256: d711138ddaebfcf5f8ec6a4283ee677298c0f5c5d374a235af92aaf0584510da
    bytes: 1204644685
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test5.jsonl
    revision: 0fe84c3912ea0c4d4a78037083943e8f0c4dd505
    sha256: 7f77571c2a6df0c2a72a3277650309f67e01e0008e18117e624633df53f81214
    bytes: 557699297
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test6.jsonl
    revision: 0fe84c3912ea0c4d4a78037083943e8f0c4dd505
    sha256: bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5
    bytes: 134303240
    redistribution: download-only
dataset_license: "dataset card: license: cc (Creative Commons); runner code MIT; problem statements remain (c) their source platforms (LeetCode, AtCoder, Codeforces)"
split: test (release_v6 = all six files, cumulative; --subset v6 = test6.jsonl increment, 175 items)
items: 1055
metric: pass@1 (one greedy sample per problem; a problem passes when the extracted program passes every public and private test case)
canary: sprint-cards-8a4b5a9f-af80-49e1-8b83-5a69a5e0e3b0
---

# LiveCodeBench (code generation)

LiveCodeBench collects competition-programming problems released after
model training cutoffs, so scores resist the contamination that makes
static code benchmarks stale. This card is the code-generation scenario
of the `code_generation_lite` dataset at **release_v6**: 1,055 problems
from LeetCode, AtCoder and Codeforces (May 2023 - April 2025: 400 + 111
+ 101 + 101 + 167 + 175 across `test.jsonl`..`test6.jsonl`), each with
public and hidden test cases. The prompt and scoring rules match the
official LiveCodeBench runner at commit
`28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24` (MIT).

## Dataset: fetch and verify, never copy

The six files total about 4.48 GB. Each is downloaded, never committed,
and verified before use (`sha256sum -c` against the front matter). A
hash mismatch stops the run. Fetch only the files a slice needs: passing
`--subset v6` fetches and verifies only `test6.jsonl` (134.3 MB, 175
problems released Jan–Apr 2025).

Each row: `question_id`, `question_title`, `question_content`,
`platform`, `contest_id`, `contest_date`, `starter_code` (empty for
stdin/stdout problems), `difficulty`, `public_test_cases` (a JSON list
of `{input, output, testtype}`), `private_test_cases` (plain JSON or
base64 + zlib + pickle encoded JSON list), and `metadata`.

## Prompt template (exact)

System message (the official generic style):

```
You are an expert Python programmer. You will be given a question (problem specification) and will generate a correct Python program that matches the specification and passes all tests.
```

User message, for a problem with starter code:

````
### Question:
{{question_content}}

### Format: You will use the following starter code to write the solution to the problem and enclose your code within delimiters.
```python
{{starter_code}}
```

### Answer: (use the provided format with backticks)

````

User message, for a stdin/stdout problem (no starter code):

````
### Question:
{{question_content}}

### Format: Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). Enclose your code within delimiters as follows. Ensure that when the python program runs, it reads the inputs, runs the algorithm and writes output to STDOUT.
```python
# YOUR CODE HERE
```

### Answer: (use the provided format with backticks)

````

Sampling for scored runs: greedy (temperature 0), one sample per
problem.

## Answer extraction (exact)

Strip any `<think>...</think>` prefix, then extract the **last**
complete fenced block delimited by lines containing ```` ``` ````
(`lines[fences[-2] + 1 : fences[-1]]`, matching upstream
`lcb_runner/utils/extraction_utils.py` at `28fef95ea8c9`; for a single
fenced block this is also the first block). Fewer than two fence lines
means no extracted code and scores as failed.

## Scoring rule (exact)

**pass@1.** The extracted program is executed against every test case,
public and private (private cases decoded via base64 -> zlib -> pickle
-> JSON as the official loader decodes them), with a 6-second timeout
per test case in an isolated `python3 -I` subprocess:

- `testtype: stdin`: the program runs with the case's `input` on stdin;
  stdout lines stripped of trailing whitespace must match `output`
  (with `1e-6` float tolerance on numeric tokens).
- `testtype: functional`: `Solution().<func_name>(*parsed_args)` must
  equal the parsed expected output.

A problem passes when every case passes. Compile errors, timeouts and
nonzero exits fail the problem. Generated code is untrusted: score it
in a container or VM, as the README says of all candidate code. The
headline metric is the fraction of problems passed (pass@1), also
reported by difficulty (easy/medium/hard) and by release file.

## Run commands

### 1. Standalone runner (`benchmarks/run.py`)

Verify `v6` (`test6.jsonl`) or full `release_v6` SHA-256 digests:

```sh
python3 benchmarks/run.py livecodebench --subset v6 --verify-only
python3 benchmarks/run.py livecodebench --subset release_v6 --verify-only
```

Against any OpenAI-style endpoint (`/v1/chat/completions`):

```sh
python3 benchmarks/run.py livecodebench --api openai \
  --base-url "$BASE_URL" --api-key-env OPENAI_API_KEY --model "$MODEL" --width 8 --max-tokens 16384
```

Against any Anthropic-style endpoint (`/v1/messages`):

```sh
python3 benchmarks/run.py livecodebench --api anthropic \
  --base-url "$BASE_URL" --api-key-env ANTHROPIC_API_KEY --model "$MODEL" --width 8 --max-tokens 16384
```

*(Flag form `--benchmark livecodebench` is also accepted; add
`--subset v6` for the 175-problem Jan–Apr 2025 increment or `--limit N`
for a quick proof slice.)*

### 2. Official `lcb_runner` / `lm-evaluation-harness` adapter notes

LiveCodeBench evaluates multi-file hidden test cases via code execution
rather than static text matching in `lm_eval` (if driving via custom
`lm_eval` code tasks, `HF_ALLOW_CODE_EVAL=1` and
`--confirm_run_unsafe_code` are required inside a sandbox). Upstream
`LiveCodeBench/LiveCodeBench@28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24`
can also be pointed directly at any OpenAI `/v1/chat/completions`
endpoint (`OPENAI_BASE_URL` / `--base_url`) or via a thin `/v1/messages`
adapter:

```sh
OPENAI_API_KEY="${OPENAI_API_KEY:-EMPTY}" python3 -m lcb_runner.runner.main \
  --model "$MODEL" --scenario codegeneration --release_version release_v6 \
  --temperature 0.0 --n 1 --evaluate --base_url "${BASE_URL%/v1}/v1"
```

## DONE-WHEN

A full run prints pass@1 overall, by difficulty, and by release file; a
`--subset v6 --limit 10` run over `test6.jsonl` scores the same problems
the same way when repeated (greedy).

canary: sprint-cards-8a4b5a9f-af80-49e1-8b83-5a69a5e0e3b0
