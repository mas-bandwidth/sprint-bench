---
family: policy
language: starlark
slot: starlark-nova-sprint-policy
base: 439af68354f0e26373025f2ed6f656baa8bfa548
owned: rules/default.star
revision: 1
cases_sha256: 6b5e5c8d0ff73fcd78add019565233d8be3e7eabc4a635d990b2c7e86cca1bfe
bundle_sha256: 3ab52750e06980313f888406bd6944f9e48ccc38cbcdeb7a239e52c9396db658
---
tier: flash
PRIORITY: normal
PATHS: rules/default.star
NEEDS: none
TEST: the 99 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
The sprint coordinator's dealing questions. `rules/default.star` is a sprint policy rule (the policy a sprint coordinator runs), written in Starlark; every function in it (`order`, `rows`, `reads`, `verdict`, `stitch`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies.

`SPEC.md` is the whole specification: the inputs each function is called with and the decision it returns; the rule never fails on these inputs. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/default.star; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
