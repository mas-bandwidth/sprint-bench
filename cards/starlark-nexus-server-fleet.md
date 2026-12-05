---
family: policy
language: starlark
slot: starlark-nexus-server-fleet
base: d364d7762ffe620bbe7a53d116ea87aabd74f0d9
owned: rules/server/fleet.star
revision: 1
cases_sha256: 10fc12b99fad84a9b5e2f24c96bf0da74d57dceab8d4f513973d94837fc1c9af
bundle_sha256: c9c5c1a9babb3b2af93b80e35b976e9004b28848a6f48f20f67b4dbf9fb04f2d
---
tier: pro
PRIORITY: normal
PATHS: rules/server/fleet.star
NEEDS: none
TEST: the 219 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
The fleet for the AIs: where an ssh call reaches, and the fleet's read verbs. `rules/server/fleet.star` is a UI policy rule (what the server decides for the UI), written in Starlark; every function in it (`ssh_target`, `fleet`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies.

`SPEC.md` is the whole specification: the inputs each function is called with and the decision it returns; the rule never fails on these inputs. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/server/fleet.star; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
