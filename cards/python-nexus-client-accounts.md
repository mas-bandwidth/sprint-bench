---
family: policy
language: python
slot: python-nexus-client-accounts
base: 3a1d22f5120a0134dda428a8e185a9e73787ef41
owned: rules/client/accounts.py
revision: 1
cases_sha256: 9f761c4797ac61eb2ce702be2a0926bf483ec5998c44526ebec201300b43c6b2
bundle_sha256: 1eda2c99f997360c42821e23f88142cffbba3d1581123aea07dbd1b0f10af848
---
tier: flash
PRIORITY: normal
PATHS: rules/client/accounts.py
NEEDS: none
TEST: the 128 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
The account picker: how an AI tab's window shows its accounts and binds the picker's keys. `rules/client/accounts.py` is a UI rule (what a client window shows and does), written in Python 3; every function in it (`describe`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies.

`SPEC.md` is the whole specification: the inputs each function is called with and the decision it returns; the rule never fails on these inputs. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/client/accounts.py; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
