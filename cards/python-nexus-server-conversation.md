---
family: policy
language: python
slot: python-nexus-server-conversation
base: 60a6611a67f53fdda9ee0cd95502d8a5ad6626c6
owned: rules/server/conversation.py
revision: 1
cases_sha256: ec300157e0f0a959e32b2fcd1d2b7d5527a91e444b1ea71a0f27e88c124103c4
bundle_sha256: 7205e6a5ab89b14ee57c14cbcfc2f2005cfbfae5f76a153dae2d4a98c0e277ba
---
tier: pro
PRIORITY: normal
PATHS: rules/server/conversation.py
NEEDS: none
TEST: the 503 public decision vectors in vectors/public.jsonl
DONE-WHEN: sh gate.sh

### Task
The conversation application: what the server does with a submitted message, a notice and a new session. `rules/server/conversation.py` is a UI policy rule (what the server decides for the UI), written in Python 3; every function in it (`handle`) is a stub that fails with "not implemented". Implement them so that the module makes the decisions `SPEC.md` specifies. The modules it loads (`rules/server/sessions.py`) are given and are not to be changed.

`SPEC.md` is the whole specification: the inputs each function is called with, the decision it returns and the failures it raises. `README.md` says how the runner calls the module. `sh gate.sh` runs the module over the public vectors, each an input and the decision the rule must make, and names every vector whose decision differs. Further vectors that are not in the repository check the same specification, edge cases among them, so implement everything `SPEC.md` says, not only what the public vectors pin down.

Change only rules/server/conversation.py; keep each function's name and parameters. Use no clock, randomness, files or network: every input is an argument.
