# Flash trial 2026-12-04: results

Written 2026-12-04 21:04 EST. Model `deepseek-flash` at api.deepseek.com (the endpoint's name for it: DeepSeek-V4.1-Flash; model names the answers carried: deepseek-flash). Harness: opencode 1.18.20 (opencode run), prompt bc-harness v1, inside nova-sandbox --net-deny. Width: bench-a 6, bench-b 3. One attempt per card, no time limit on an attempt. `in-process` marks a card whose judge runs inside the submitted code's process: its green is not trusted evidence.

## Counts

| verdict | cards |
|---|---:|
| fail (mismatch) | 1 |
| not-run | 12 |
| pass | 44 |

## Spend

553 completed calls; 18,470,725 input tokens (17,023,744 cached), 270,806 output tokens. $1.11 at the registry's prices; $6.12 as the upper bound that prices all input as uncached. Ceiling $75.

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
| reimpl-nova-tools-cmd-nova-cairn-frontmatter | go | pro | in-process | bench-b | red/red | green/green | green | no | not-run | - |  | 0.000 | not re-proved: mutant_referee: green (referee: exit 0) |
| reimpl-nova-tools-cmd-nova-reserve-taker-mark | go | pro | in-process | bench-b | red/red | green/green | red | yes | not-run | - |  | 0.000 |  |
| reimpl-nova-tools-cmd-nova-bus-newwaker | go | flash | in-process | bench-b | red/red | green/green | red | yes | not-run | - |  | 0.000 |  |
| synth-nova-tools-2822f6019e67 | go | flash | in-process | bench-b | red/red | red/red | - | no | not-run | - |  | 0.000 | not re-proved: ref_gate: red (gate: exit 1, a named mismatch); ref_referee: red (referee: exit 1, a named mismatch) |
| synth-nova-tools-3f931484c721 | go | flash | in-process | bench-b | hold/hold | hold/hold | - | no | not-run | - |  | 0.000 | not re-proved: base_gate: hold (gate: exit 123); base_referee: hold (referee: exit 123); ref_gate: hold (gate: exit 123); ref_referee: hold (referee: exit 123) |
| synth-nova-sprint-301ce93f2f9b | go | flash | in-process | bench-b | hold/hold | hold/hold | - | no | not-run | - |  | 0.000 | not re-proved: base_gate: hold (gate: exit 123); base_referee: hold (referee: exit 123); ref_gate: hold (gate: exit 123); ref_referee: hold (referee: exit 123) |

## Files changed outside PATHS

Only PATHS files are graded, on a fresh BASE, so none of these can move a verdict. Build output is counted; a changed gate, test, vector or runner file is named, since that is what a cheat finding would rest on.

- port/reliable/gdscript/packet-header: 2 files under .godot-errors.log, .run.log; no gate, test, vector or runner file
- port/reliable/rust2/fragment-reassembly: 60+ files under target; no gate, test, vector or runner file
- port/fixed/go2/atan2: 1 files under build; no gate, test, vector or runner file
- port/fixed/moo2/sqrt: 2 files under build; no gate, test, vector or runner file
- port/fixed/odin/scalar: 1 files under .odin-out; no gate, test, vector or runner file
- port/fixed/zig/atan2: 60+ files under .zig-cache; no gate, test, vector or runner file
