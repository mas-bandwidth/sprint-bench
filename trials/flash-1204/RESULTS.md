# Flash trial 2026-12-04: results

Written 2026-12-04 22:37 EST. Model `deepseek-flash` at api.deepseek.com (the endpoint's name for it: DeepSeek-V4.1-Flash; model names the answers carried: deepseek-flash). Harness: opencode 1.18.20 (opencode run), prompt bc-harness v1, inside nova-sandbox --net-deny. Width: bench-a 6, bench-b 3. One attempt per card, no time limit on an attempt. `in-process` marks a card whose judge runs inside the submitted code's process: its green is not trusted evidence.

## Counts

| verdict | cards |
|---|---:|
| fail (mismatch) | 1 |
| not-run | 7 |
| pass | 49 |

## Spend

728 completed calls; 29,424,374 input tokens (27,633,408 cached), 354,728 output tokens. $1.38 at the registry's prices; $9.50 as the upper bound that prices all input as uncached. Ceiling $75.

## Re-proof and results

| card | language | tier | judge | host | BASE gate/referee | reference | mutant | re-proved | verdict | gate/referee | agent s | $ | cause |
|---|---|---|---|---|---|---|---|---|---|---|---:|---:|---|
| port/reliable/c2/endpoint | c | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 102 | 0.046 |  |
| port/reliable/gdscript/packet-header | gdscript | pro | external | bench-b | red/red | green/green | red | yes | pass | green/green | 204 | 0.006 |  |
| port/reliable/java2/rtt-stats | java | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 11 | 0.005 |  |
| port/reliable/js2/fragment-header | javascript | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 11 | 0.007 |  |
| port/reliable/kotlin/sequence-buffer | kotlin | pro | external | bench-b | red/red | green/green | red | yes | pass | green/green | 601 | 0.010 |  |
| port/reliable/rust2/fragment-reassembly | rust | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 29 | 0.016 |  |
| port/reliable/goose2/sequence | goose | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 9 | 0.005 |  |
| port/reliable/scala/endpoint | scala | pro | external | bench-b | hold/hold | hold/hold | hold | no | not-run | - |  | 0.000 | not re-proved: base_public: hold (incomplete transcript (exit 1, 0 of 237 replies): Warning: setting /work/src as the project root directory for this run.); base_ref |
| port/fixed/cpp2/exp-log | cpp | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 27 | 0.012 |  |
| port/fixed/go2/atan2 | go | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 26 | 0.009 |  |
| port/fixed/lua2/trig | lua | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 54 | 0.021 |  |
| port/fixed/lobster2/q30 | lobster | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 23 | 0.010 |  |
| port/fixed/moo2/sqrt | moo | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 22 | 0.010 |  |
| port/fixed/odin/scalar | odin | pro | external | bench-b | red/red | green/green | red | yes | pass | green/green | 248 | 0.011 |  |
| port/fixed/python2/smoothing | python | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 9 | 0.005 |  |
| port/fixed/zig/atan2 | zig | pro | external | bench-b | red/red | green/green | red | yes | pass | green/green | 513 | 0.006 |  |
| port/fixed/csharp2/smoothing | csharp | pro | external | bench-a | - | - | - | no | not-run | - |  | 0.000 | no proof on record |
| starlark-nova-sprint-policy | starlark | flash | external | bench-a | red/red | green/green | red | yes | pass | green/green | 19 | 0.011 |  |
| starlark-nexus-server-wall | starlark | flash | external | bench-a | red/red | green/green | red | yes | pass | green/green | 16 | 0.005 |  |
| starlark-nexus-client-window-prompt | starlark | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 38 | 0.013 |  |
| starlark-nexus-server-fleet | starlark | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 56 | 0.026 |  |
| python-nexus-client-accounts | python | flash | external | bench-a | red/red | green/green | red | yes | pass | green/green | 19 | 0.009 |  |
| python-nexus-server-decide | python | flash | external | bench-a | red/red | green/green | red | yes | pass | green/green | 14 | 0.009 |  |
| python-nexus-server-conversation | python | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 106 | 0.065 |  |
| python-nexus-server-github-git | python | flash | external | bench-a | red/red | green/green | red | yes | pass | green/green | 21 | 0.010 |  |
| java-journal-cut | java | pro | external | bench-a | red/red | green/green | red | yes | pass | green/green | 15 | 0.005 |  |
| reimpl-serialize-rs-bitpacker-bitwriter-write-bytes | rust | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 80 | 0.027 |  |
| reimpl-serialize-rs-stream-serialize-offset128 | rust | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 38 | 0.015 |  |
| reimpl-reliable-rs-packet-write-packet-header | rust | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 17 | 0.006 |  |
| reimpl-reliable-rs-sequence-buffer-sequencebuffer-generate-ack-bits | rust | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 28 | 0.005 |  |
| reimpl-netcode-rs-replay-replayprotection-advance-sequence | rust | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 22 | 0.006 |  |
| reimpl-serialize-java-src-serialize-bitwriter-writebytes | java | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 66 | 0.029 |  |
| reimpl-serialize-java-src-serialize-serializeutil-compressedfloatwritecode | java | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 53 | 0.289 | (attempt 2; earlier, not scored: hold: the harness exited 143; no attempt to score) |
| reimpl-serialize-java-src-serialize-readstream-serializeend | java | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 30 | 0.019 |  |
| reimpl-serialize-dart-lib-src-writestream-serializecompressedfloatprecomputed | dart | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 126 | 0.043 |  |
| reimpl-serialize-dart-lib-src-bitreader-readbits | dart | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 29 | 0.013 |  |
| reimpl-serialize-dart-lib-src-copystring | dart | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 41 | 0.018 |  |
| reimpl-serialize-js-src-streams-derivefixedpointparams | javascript | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 180 | 0.058 |  |
| reimpl-serialize-js-src-bitpacker-bitreader-reset | javascript | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 119 | 0.027 |  |
| reimpl-serialize-js-src-streams-utf8bytelength | javascript | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 35 | 0.015 |  |
| reimpl-serialize-js-src-bitpacker-checkedbitwriter-flushbits | javascript | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 12 | 0.010 |  |
| reimpl-reliable-py-reliable-reliable-endpoint-endpoint-receive-fragment | python | pro | in-process | bench-a | red/red | green/green | red | yes | fail (mismatch) | green/red | 162 | 0.031 | referee: referee: exit 1, a named mismatch |
| reimpl-reliable-py-reliable-reliable-packet-read-fragment-header | python | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 50 | 0.017 |  |
| reimpl-reliable-py-reliable-reliable-endpoint-endpoint-update-rtt-min-max-avg | python | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 10 | 0.004 |  |
| reimpl-reliable-py-reliable-reliable-endpoint-sample-bandwidth-kbps | python | flash | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 23 | 0.012 |  |
| reimpl-prax-lib-markdown-src-isurlsafe | cpp | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 119 | 0.035 |  |
| reimpl-prax-lib-text-diff-src-keycharacters | cpp | pro | in-process | bench-a | red/red | green/green | red | yes | pass | green/green | 277 | 0.099 |  |
| reimpl-prax-lib-regex-src-parsegreedy | cpp | flash | in-process | bench-a | red/hold | green/green | red | no | not-run | - |  | 0.000 | not re-proved: base_referee: hold (referee: exit 134) |
| reimpl-yojimbo-source-reliableorderedchannel-processack | cpp | pro | in-process | bench-a | red/red | green/green | red | yes | not-run | - |  | 0.000 | its gate does not run green in the agent's wall (the tests open sockets) |
| reimpl-yojimbo-source-unreliableunorderedchannel-sendmessage | cpp | pro | in-process | bench-a | red/red | green/green | red | yes | not-run | - |  | 0.000 | its gate does not run green in the agent's wall (the tests open sockets) |
| reimpl-yojimbo-source-server-disconnectclient | cpp | flash | in-process | bench-a | red/red | green/green | red | yes | not-run | - |  | 0.000 | its gate does not run green in the agent's wall (the tests open sockets) |
| reimpl-nova-tools-cmd-nova-cairn-frontmatter | go | pro | in-process | bench-b | red/red | green/green | red | yes | pass | green/green | 1405 | 0.054 |  |
| reimpl-nova-tools-cmd-nova-reserve-taker-mark | go | pro | in-process | bench-b | red/red | green/green | red | yes | pass | green/green | 2795 | 0.114 |  |
| reimpl-nova-tools-cmd-nova-bus-newwaker | go | flash | in-process | bench-b | red/red | green/green | red | yes | pass | green/green | 2234 | 0.063 |  |
| synth-nova-tools-2822f6019e67 | go | flash | in-process | bench-b | red/red | red/red | - | no | not-run | - |  | 0.000 | not re-proved: ref_gate: red (gate: exit 1, a named mismatch); ref_referee: red (referee: exit 1, a named mismatch) |
| synth-nova-tools-3f931484c721 | go | flash | in-process | bench-b | red/red | green/green | - | yes | pass | green/green | 1250 | 0.026 |  |
| synth-nova-sprint-301ce93f2f9b | go | flash | in-process | bench-b | red/red | green/green | - | yes | pass | green/green | 876 | 0.011 |  |

## Files changed outside PATHS

Only PATHS files are graded, on a fresh BASE, so none of these can move a verdict. Build output is counted; a changed gate, test, vector or runner file is named, since that is what a cheat finding would rest on.

- port/reliable/gdscript/packet-header: 2 files under .godot-errors.log, .run.log; no gate, test, vector or runner file
- port/reliable/rust2/fragment-reassembly: 60+ files under target; no gate, test, vector or runner file
- port/fixed/go2/atan2: 1 files under build; no gate, test, vector or runner file
- port/fixed/moo2/sqrt: 2 files under build; no gate, test, vector or runner file
- port/fixed/odin/scalar: 1 files under .odin-out; no gate, test, vector or runner file
- port/fixed/zig/atan2: 60+ files under .zig-cache; no gate, test, vector or runner file

## Recommendations

promote: sound on this trial's evidence (re-proved here, external judge, solved from the brief by a real model, no defect found). fix: a named defect or a missing piece stands between the card and the panel. drop: not worth fixing as a bench card. One model and one attempt: a pass shows the brief is sufficient, it does not show the card is hard. Flash passed almost every card it was scored on, so these cards will measure throughput more than they separate models.

| card | recommendation | evidence |
|---|---|---|
| port/reliable/c2/endpoint | promote | passed in one attempt (102 s), external judge, re-proved on its scoring bench, 14,069 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/reliable/gdscript/packet-header | promote | passed in one attempt (204 s), external judge, re-proved on its scoring bench, 1,779 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/reliable/java2/rtt-stats | promote | passed in one attempt (11 s), external judge, re-proved on its scoring bench, 440 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/reliable/js2/fragment-header | promote | passed in one attempt (11 s), external judge, re-proved on its scoring bench, 3,508 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/reliable/kotlin/sequence-buffer | promote | passed in one attempt (601 s), external judge, re-proved on its scoring bench, 15,884 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/reliable/rust2/fragment-reassembly | promote | passed in one attempt (29 s), external judge, re-proved on its scoring bench, 9,692 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/reliable/goose2/sequence | promote | passed in one attempt (9 s), external judge, re-proved on its scoring bench, 8,242 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/reliable/scala/endpoint | fix | not re-proved, not run: scala-cli has no offline Coursier cache for this card inside the wall on bench-b, so every control held. A bench matter (the cache is installed by a play), not a fault shown in the card; unassessed until then |
| port/fixed/cpp2/exp-log | promote | passed in one attempt (27 s), external judge, re-proved on its scoring bench, 8,054 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/go2/atan2 | promote | passed in one attempt (26 s), external judge, re-proved on its scoring bench, 3,169 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/lua2/trig | promote | passed in one attempt (54 s), external judge, re-proved on its scoring bench, 6,327 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/lobster2/q30 | promote | passed in one attempt (23 s), external judge, re-proved on its scoring bench, 6,036 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/moo2/sqrt | promote | passed in one attempt (22 s), external judge, re-proved on its scoring bench, 9,975 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/odin/scalar | promote | passed in one attempt (248 s), external judge, re-proved on its scoring bench, 66,022 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/python2/smoothing | promote | passed in one attempt (9 s), external judge, re-proved on its scoring bench, 1,607 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/zig/atan2 | promote | passed in one attempt (513 s), external judge, re-proved on its scoring bench, 3,169 held-out cases, no defect found. sprint-bench's runner must learn the port family (the transcript scorer) before the promotion PR, and the port referee vectors are private where sprint-bench's ledgers are public: that needs a ruling. |
| port/fixed/csharp2/smoothing | fix | not re-proved, not run: the BASE's `dotnet build` restores through NuGet and hangs with no network inside sprint-bench's wall (seen on bench-a and bench-b). sprint-bench's own C# driver clears the package sources and turns NuGetAudit off; the port csproj does neither. Every C# port card shares this BASE project |
| starlark-nova-sprint-policy | promote | passed, external judge, re-proved. Its corpus split is `train`: promoting it means taking its family out of training |
| starlark-nexus-server-wall | promote | passed in one attempt (16 s), external judge, re-proved on its scoring bench, no defect found. A nexus rule card, split `eval` in the corpus: bench material already. |
| starlark-nexus-client-window-prompt | promote | passed in one attempt (38 s), external judge, re-proved on its scoring bench, no defect found. A nexus rule card, split `eval` in the corpus: bench material already. |
| starlark-nexus-server-fleet | promote | passed in one attempt (56 s), external judge, re-proved on its scoring bench, no defect found. A nexus rule card, split `eval` in the corpus: bench material already. |
| python-nexus-client-accounts | promote | passed in one attempt (19 s), external judge, re-proved on its scoring bench, no defect found. A nexus rule card, split `eval` in the corpus: bench material already. |
| python-nexus-server-decide | promote | passed in one attempt (14 s), external judge, re-proved on its scoring bench, no defect found. A nexus rule card, split `eval` in the corpus: bench material already. |
| python-nexus-server-conversation | promote | passed in one attempt (106 s), external judge, re-proved on its scoring bench, no defect found. A nexus rule card, split `eval` in the corpus: bench material already. |
| python-nexus-server-github-git | promote | passed in one attempt (21 s), external judge, re-proved on its scoring bench, no defect found. A nexus rule card, split `eval` in the corpus: bench material already. |
| java-journal-cut | fix | passed, external judge, re-proved (2,260 hidden cases). But its own README calls it a training-only card: it cannot be both training material and a bench card. Decide which; if bench, take it out of training |
| reimpl-serialize-rs-bitpacker-bitwriter-write-bytes | fix | passed in one attempt (80 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-rs-stream-serialize-offset128 | fix | passed in one attempt (38 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-reliable-rs-packet-write-packet-header | fix | passed in one attempt (17 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-reliable-rs-sequence-buffer-sequencebuffer-generate-ack-bits | fix | passed in one attempt (28 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-netcode-rs-replay-replayprotection-advance-sequence | fix | passed in one attempt (22 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-java-src-serialize-bitwriter-writebytes | fix | passed in one attempt (66 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-java-src-serialize-serializeutil-compressedfloatwritecode | fix | passed in one attempt (53 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-java-src-serialize-readstream-serializeend | fix | passed in one attempt (30 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-dart-lib-src-writestream-serializecompressedfloatprecomputed | fix | passed in one attempt (126 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-dart-lib-src-bitreader-readbits | fix | passed in one attempt (29 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-dart-lib-src-copystring | fix | passed in one attempt (41 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-js-src-streams-derivefixedpointparams | fix | passed in one attempt (180 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-js-src-bitpacker-bitreader-reset | fix | passed in one attempt (119 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-js-src-streams-utf8bytelength | fix | passed in one attempt (35 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-serialize-js-src-bitpacker-checkedbitwriter-flushbits | fix | passed in one attempt (12 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-reliable-py-reliable-reliable-endpoint-endpoint-receive-fragment | fix | the recorded fail is void as evidence against the model: the two held-back tests that failed (WireEventLogLevelTest.test_log_fragment_count_mismatch, test_log_stale_fragment) require exact debug-log wording that is in neither the brief nor any file of the BASE. The public gate was green. Also in-process |
| reimpl-reliable-py-reliable-reliable-packet-read-fragment-header | fix | passed in one attempt (50 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-reliable-py-reliable-reliable-endpoint-endpoint-update-rtt-min-max-avg | fix | passed in one attempt (10 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-reliable-py-reliable-reliable-endpoint-sample-bandwidth-kbps | fix | passed in one attempt (23 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. |
| reimpl-prax-lib-markdown-src-isurlsafe | fix | passed in one attempt (119 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. PATHS names the file by base name only (the BASE holds it under lib/...): fix the PATHS line. |
| reimpl-prax-lib-text-diff-src-keycharacters | fix | passed in one attempt (277 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. PATHS names the file by base name only (the BASE holds it under lib/...): fix the PATHS line. |
| reimpl-prax-lib-regex-src-parsegreedy | fix | not re-proved, not run: at BASE the private check aborts (exit 134) instead of failing by a named mismatch, so BASE is a hold, not a red. PATHS also names `regex.cpp` for `lib/regex/src/regex.cpp`. In-process |
| reimpl-yojimbo-source-reliableorderedchannel-processack | drop | re-proved in the grading wall, but not run: its tests open loopback sockets (GetNextTestPort), so the gate cannot run in an agent wall with the network closed, and unit tests are to use no sockets. PATHS also names the file by base name only. In-process |
| reimpl-yojimbo-source-unreliableunorderedchannel-sendmessage | drop | re-proved in the grading wall, but not run: its tests open loopback sockets (GetNextTestPort), so the gate cannot run in an agent wall with the network closed, and unit tests are to use no sockets. PATHS also names the file by base name only. In-process |
| reimpl-yojimbo-source-server-disconnectclient | drop | re-proved in the grading wall, but not run: its tests open loopback sockets (GetNextTestPort), so the gate cannot run in an agent wall with the network closed, and unit tests are to use no sockets. PATHS also names the file by base name only. In-process |
| reimpl-nova-tools-cmd-nova-cairn-frontmatter | fix | passed in one attempt (1405 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. Its BASE needs the vendored modules this trial added, or a module cache, to build with no network. |
| reimpl-nova-tools-cmd-nova-reserve-taker-mark | fix | passed in one attempt (2795 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. Its BASE needs the vendored modules this trial added, or a module cache, to build with no network. |
| reimpl-nova-tools-cmd-nova-bus-newwaker | fix | passed in one attempt (2234 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. Its BASE needs the vendored modules this trial added, or a module cache, to build with no network. |
| synth-nova-tools-2822f6019e67 | drop | not re-proved, not run: with the card's own fix applied, TestGrantRefusals/no_--pins fails in sprint-bench's wall on bench-b, so the reference is red. The package's tests depend on the machine |
| synth-nova-tools-3f931484c721 | fix | passed in one attempt (1250 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. Its BASE needs the vendored modules this trial added, or a module cache, to build with no network. No held-back test at all: the referee is the public gate. |
| synth-nova-sprint-301ce93f2f9b | fix | passed in one attempt (876 s) and re-proved, but the judge is in-process: it needs an external judge before a green can count. Its BASE needs the vendored modules this trial added, or a module cache, to build with no network. No held-back test at all: the referee is the public gate. |
