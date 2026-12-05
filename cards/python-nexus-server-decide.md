---
family: policy
language: python
slot: python-nexus-server-decide
base: 54307a5accdc3ec7b5366ec4a64dcf21cbfd565d
owned: rules/server.py
revision: 1
cases_sha256: 38dfe6dfd61bed0a877ee30e971dcb1543f57074c3cb1d459c524d07bf5ff403
bundle_sha256: 78cd188e47def61adcd355e015e4ad1c5edd84ae796af539b636edaaaf5572cd
---
tier: flash
PRIORITY: normal
PATHS: rules/server.py
NEEDS: none
TEST: the 98 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
The server's own small decisions: turn and credit timers, limits, the prompt queue, model fallback and account navigation. `rules/server.py` is a UI policy rule (what the server decides for the UI), written in Python 3; every function in it (`decide`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies.

`SPEC.md` is the whole specification: the inputs each function is called with, the decision it returns and the failures it raises. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/server.py; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
