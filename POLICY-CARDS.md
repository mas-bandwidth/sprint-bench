# Exported policy-rule cards

A policy card keeps its original trial ID, brief and BASE. Its catalog front matter pins the recipient Git bundle, rule path and private case ledger. The eight cards use the source snapshot `mas-bandwidth/sprint-corpus@e75c386e0efcc96873cfed55d613a4cf10d5eee2`, under `starlark/`. Python and Starlark use the same decision protocol.

The operator supplies `SPRINT_BENCH_POLICY_BUNDLES/<card-id>.bundle` and `SPRINT_BENCH_POLICY_LEDGERS/<card-id>.jsonl` through their respective directory environment variables. The bundle bytes must match the card's bundle digest. The ledger is the authenticated original referee's EXPECTED block, including its trailing newline. Its digest must match the card's private ledger pin. The grader derives each public and private request from its ID, call and arguments. The submission sees just the request and its isolated BASE. The parent compares the complete set of typed JSON decisions. Each semantic mismatch has a deterministic case ID and the receipt binds the ordered request and expected-decision digests.

The candidate gate requires the tools the original BASE gate declares (Python 3.11+ or Go 1.25+ with the bundled vendor tree) and the Linux candidate wall. Use `sh run.sh <card-id> <submission-dir>` for a local grading run.
