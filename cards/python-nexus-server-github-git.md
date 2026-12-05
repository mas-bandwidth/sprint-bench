---
family: policy
language: python
slot: python-nexus-server-github-git
base: 77feded2e35e5b77253fafc1ca89c858b98eb48d
owned: rules/server/github.py
revision: 1
cases_sha256: bb95be531c95577a02cfe50f9d6ecbada142914709dc81baa6bda897a286d470
bundle_sha256: 012545d5f321b42b158f8cfcbbe88ff0699dc9c7cc99ce74a46dac3c623bb746
---
tier: flash
PRIORITY: normal
PATHS: rules/server/github.py
NEEDS: none
TEST: the 76 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
A repository's release and git-connect's clone, fetch and push: what the server runs and which repository each reaches. `rules/server/github.py` is a UI policy rule (what the server decides for the UI), written in Python 3; every function in it (`github_release`, `github_git`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies.

`SPEC.md` is the whole specification: the inputs each function is called with and the decision it returns; the rule never fails on these inputs. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/server/github.py; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
