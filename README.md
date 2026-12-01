# sprint-bench

Proven trial cards and scoring for testing coding work: 174 small
implementation tasks for the seventeen code generators of
[mas-bandwidth/schema](https://github.com/mas-bandwidth/schema), each
proven solvable from its brief alone, with the referee that scored the
proofs and the complete case ledgers it scored against.

sprint-bench measures the kind of work [nova-sprint](https://github.com/mas-bandwidth/nova-sprint) does: many agents working stand-alone cards in parallel, each card self-contained, each result checked before it counts.

With **sprint-bench**, you can:

* Run one card end to end on your own machine and get a pass/fail verdict
* Score a solution against the full published case ledger for its slot
* Test coding agents and models on the standard benchmarks being added under `benchmarks/`

## Quick start

```sh
./run.sh cards/python2/ranged-integers.md /path/to/solution
```

A solution is a directory of files at schema-repository-relative paths.
The last line of output is a JSON verdict. You need `git`, Python 3.11+
and Go 1.26, plus the toolchain for the card's language (the docs list
them all).

AGPL-3.0, as [mas-bandwidth/schema](https://github.com/mas-bandwidth/schema).
See `LICENSE`.

For more information, please ask your AI to [read the docs](docs/README.md).
