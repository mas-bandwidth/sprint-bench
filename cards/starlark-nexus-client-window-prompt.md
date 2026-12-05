---
family: policy
language: starlark
slot: starlark-nexus-client-window-prompt
base: 5d4e2457ed16428a9fa84fa0b0edde2580e56124
owned: rules/client/window.star
revision: 1
cases_sha256: 28d508cdd13c7f4bf706618ff7a98923de0d376bcba95f7d98f6b8e261f3254a
bundle_sha256: 6f2d0a9d97d83080a80a1548fe6a433567dbff9a1feaae25d186dcf1381cd4c7
---
tier: pro
PRIORITY: normal
PATHS: rules/client/window.star
NEEDS: none
TEST: the 366 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
The window's prompt keys: what Enter and its chords do with the typed prompt, and the window's small settings. `rules/client/window.star` is a UI rule (what a client window shows and does), written in Starlark; every function in it (`handle`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies.

`SPEC.md` is the whole specification: the inputs each function is called with and the decision it returns; the rule never fails on these inputs. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/client/window.star; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
