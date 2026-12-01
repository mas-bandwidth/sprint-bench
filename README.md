# sprint-bench

Proven trial cards and scoring for testing coding work.

sprint-bench measures a model or a serving stack on **wide work**:
many coding agents at once, each implementing one feature of a spec in
one of 17 languages from a stand-alone card, with every result checked
before it counts. The score is cards passed, and passing cards per hour
at full width — not single-request speed. It is the benchmark for the
kind of work [nova-sprint](https://github.com/mas-bandwidth/nova-sprint)
does, and it was built to push
[inky](https://github.com/robotgamedevelopers/inky), a local inference
engine for exactly that load.

## Run the whole benchmark

```sh
./bench --width 8 --api openai --base-url https://your-endpoint --model your-model
```

This fans all 174 cards out at the chosen width against any OpenAI-style
(`/v1/chat/completions`) or Anthropic-style (`/v1/messages`) endpoint,
one agent attempt per card, scores each attempt with the card's gate and
referee, and prints the per-language table and passing cards per hour.
`--lang` and `--limit` run a subset. A run takes a while and a real
endpoint; `./bench --width 2 --lang python2 --limit 2 ...` proves the
loop in minutes.

## Score one card

```sh
./run.sh cards/python2/ranged-integers.md /path/to/solution
```

A solution is a directory of files at schema-repository-relative paths.
The last line of output is a JSON verdict.

You need `git`, Python 3.11+ and Go 1.26, plus the toolchain for each
card's language (the docs list them all).

AGPL-3.0, as [mas-bandwidth/schema](https://github.com/mas-bandwidth/schema).
See `LICENSE`.

For more information, please ask your AI to [read the docs](docs/README.md).
