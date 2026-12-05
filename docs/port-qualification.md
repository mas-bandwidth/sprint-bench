# Qualifying port cards

The candidate card IDs preserve their original trial names, for example
`port/fixed/python2/smoothing`. Each card pins its original BASE, the digest
of all files in that BASE, and the digest of the native port vector file. The
brief body is the original trial input.

Install the BASE exports under `$SPRINT_BENCH_PORT_BASES/<base commit>`.
Use a clean checkout of the private port reference repository with
`SPRINT_BENCH_PORT_REFEREE` pointing to its `ports` directory. Set up the
ordinary sprint-bench Linux toolchain environment. Run:

    ./run.sh port/fixed/python2/smoothing submission-overlay

The trusted parent restages the pinned runner for the public and held-back
checks separately and overlays only the declared module. It gives the native
runner an ordered sequence of requests. It compares the returned tokens
outside the candidate process, after checking that the complete transcript
matches the expected record count and framing. Exact tokens and the original
per-token floating tolerances both apply. The receipt names the first
mismatching case. A missing reply, extra reply, incomplete build, or malformed
transcript holds the grade. A grading deadline records a timeout.

BASE, reference, and compiling mutant proofs bind the same brief, BASE,
ledger, and scorer. A promoted card additionally needs the project's
independent reviews, solve evidence, and required controls.
