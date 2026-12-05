---
family: policy
language: starlark
slot: starlark-nexus-server-wall
base: 19b8900c4e2efea618c5d28e21fa1c0bd9bea2fc
owned: rules/server/wall.star
revision: 1
cases_sha256: 789ce0b5988fe02fd1e4bf1753c525b2c4e3ff6c0e604d854b33c90fb55ee893
bundle_sha256: f2b6000cb44e5ee4e4c6be334df158b7007cb851b97f059599890631dbb3adab
---
tier: flash
PRIORITY: normal
PATHS: rules/server/wall.star
NEEDS: none
TEST: the 65 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
The process wall: the directories the server and every process it starts may read and write. `rules/server/wall.star` is a UI policy rule (what the server decides for the UI), written in Starlark; every function in it (`process_wall`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies.

`SPEC.md` is the whole specification: the inputs each function is called with and the decision it returns; the rule never fails on these inputs. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/server/wall.star; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
