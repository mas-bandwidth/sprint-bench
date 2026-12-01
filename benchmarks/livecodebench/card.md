---
name: livecodebench
benchmark_version: LiveCodeBench code generation, release_v6 (lite), cumulative May 2023 - April 2025
harness_version: benchmarks/run.py driving the official LiveCodeBench runner, pinned below
dataset_sources:
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test.jsonl
    sha256: 2bd02b38beb48e8c46b5b9987095d999ff38cd8efc255ea5d58974317c48f63f
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test2.jsonl
    sha256: 095df7c5daf15f882c51a9deb84085cff1e073495a5dbcf95015a564d485f3a3
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test3.jsonl
    sha256: 28ed26cc83363ce3f1fe2d5fad9f8393077beb1907b167a31bd3b32f80801b79
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test4.jsonl
    sha256: d711138ddaebfcf5f8ec6a4283ee677298c0f5c5d374a235af92aaf0584510da
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test5.jsonl
    sha256: 7f77571c2a6df0c2a72a3277650309f67e01e0008e18117e624633df53f81214
    redistribution: download-only
  - url: https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test6.jsonl
    sha256: bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5
    redistribution: download-only
dataset_license: "dataset card: license: cc (Creative Commons); runner code MIT; problem statements remain (c) their source platforms (LeetCode, AtCoder, Codeforces)"
split: test (release_v6 = all six files, cumulative)
items: 1055
metric: pass@1 (one greedy sample per problem; a problem passes when the extracted program passes every public and private test case)
canary: sprint-cards-8a4b5a9f-af80-49e1-8b83-5a69a5e0e3b0
---

# LiveCodeBench (code generation)

LiveCodeBench collects competition-programming problems released after
model training cutoffs, so scores resist the contamination that makes
static code benchmarks stale. This card is the code-generation scenario
of the `code_generation_lite` dataset at **release_v6**: 1,055 problems
from LeetCode, AtCoder and Codeforces (May 2023 - April 2025), each with
public and hidden test cases. The runner code is the official
LiveCodeBench runner at commit
`28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24` (MIT), fetched by the same
pin-and-verify rule as the data.

## Dataset: fetch and verify, never copy

The six files total about 4.4 GB. Each is downloaded, never committed,
and verified before use (`sha256sum -c` against the front matter; the
`test6.jsonl` hash above was additionally checked against the file
itself). A hash mismatch stops the run. Fetch only the files a slice
needs: a `--limit` run over the v6 increment reads only `test6.jsonl`.

Each row: `question_id`, `question_title`, `question_content`,
`platform`, `question_date`, `starter_code` (empty for stdin/stdout
problems), `difficulty`, `public_test_cases` (a JSON list of
`{input, output, testtype}`), `private_test_cases` (the same list,
base64-zlib encoded), and `metadata`.

## Prompt template (exact)

System message (the official generic style):

```
You are an expert Python programmer. You will be given a question (problem specification) and will generate a correct Python program that matches the specification and passes all tests.
```

User message, for a problem with starter code:

```
### Question:
{{question_content}}

### Format: You will use the following starter code to write the solution to the problem and enclose your code within delimiters.
```python
{{starter_code}}
```

### Answer: (use the provided format with backticks)

```

User message, for a stdin/stdout problem (no starter code):

```
### Question:
{{question_content}}

### Format: Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). Enclose your code within delimiters as follows. Ensure that when the python program runs, it reads the inputs, runs the algorithm and writes output to STDOUT.
```python
# YOUR CODE HERE
```

### Answer: (use the provided format with backticks)

```

Sampling for scored runs: greedy (temperature 0), one sample per
problem.

## Answer extraction (exact)

The first complete fenced block whose opening fence line contains
```` ``` ```` (the official `extract_code` for the generic style): the
lines between the first fence line and the next fence line. No fence,
no code: the problem scores as failed. Nothing after the closing fence
is read.

## Scoring rule (exact)

**pass@1.** The extracted program is executed against every test case,
public and private (private cases decoded from their base64-zlib
form: base64, zlib, then a pickled test list, as the official loader
decodes it), with a 6-second timeout per problem (the official
runner's default) in a subprocess with no network:

- `testtype: stdin`: the program runs with the case's `input` on stdin;
  stdout, stripped of trailing whitespace, must equal `output` exactly.
- `testtype: functional`: the starter code's function is called with
  the case's parsed arguments; the return value must equal the parsed
  expected output.

A problem passes when every case passes. Compile errors, timeouts and
nonzero exits fail the problem. Generated code is untrusted: score it
in a container or VM, as the README says of all candidate code. The
headline metric is the fraction of problems passed (pass@1), also
reported by difficulty (easy/medium/hard) and by release file.

## Run commands

Against any OpenAI-style endpoint (`/v1/chat/completions`):

```sh
python3 benchmarks/run.py --benchmark livecodebench --api openai \
  --base-url "$BASE_URL" --api-key-env OPENAI_API_KEY --model "$MODEL"
```

Against any Anthropic-style endpoint (`/v1/messages`):

```sh
python3 benchmarks/run.py --benchmark livecodebench --api anthropic \
  --base-url "$BASE_URL" --api-key-env ANTHROPIC_API_KEY --model "$MODEL"
```

Add `--limit N` for a slice (the first N problems of the fetched
files; a slice proves the card, it is not a benchmark score).

## DONE-WHEN

A full run prints pass@1 overall and by difficulty; a `--limit 10`
run over `test6.jsonl` scores the same problems the same way when
repeated (greedy).

canary: sprint-cards-8a4b5a9f-af80-49e1-8b83-5a69a5e0e3b0
