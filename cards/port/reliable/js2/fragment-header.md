---
language: js2
library: reliable
unit: fragment-header
slot: port-reliable-fragment-header
base: 5f1ffe35cbc3146c11e156fc95967a40003c42cc
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable
revision: 1
owned: src/fragment.js
base_files_sha256: f054861d8c389b8bddf28e4cbad3d25cba1dd0cfaed9bbd6aa21227820bad2ba
cases_sha256: 059d961c1b6052ddcd69cba1c6eb65df75df09b76e5d02883e077a31812b307a
---
tier: pro
BASE: 5f1ffe35cbc3146c11e156fc95967a40003c42cc
PATHS: src/fragment.js
NEEDS: none
TEST: sh check.sh fragment-header vectors/fragment-header.vec
DONE-WHEN: sh check.sh fragment-header vectors/fragment-header.vec
TAGS: lang=js2 port=reliable unit=fragment-header surface=port base_sha=5f1ffe35cbc3146c11e156fc95967a40003c42cc

# reliable port, unit fragment-header, in JavaScript

## THE REPOSITORY

The tree at BASE is a JavaScript port of `reliable`, a C library (mas-bandwidth/reliable, BSD 3-Clause) that adds packet acknowledgment, fragmentation and reassembly on top of an unreliable datagram transport. The port is built one unit at a time, and this card is one unit: fragment split and fragment header read. The units it builds on are already ported at BASE: `src/packet-header.js` (packet-header). Use them as they are; do not edit them. Edit only `src/fragment.js`.

- `src/fragment.js`: the file you write. At BASE every function in it fails.
- `src/packet-header.js`: the packet-header unit, complete.
- `tests/driver-fragment-header.js`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/run.js` and `package.json`: the vector runner and the module type. Do not edit them.
- `vectors/fragment-header.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENCE-reliable`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

A packet too large to send whole is split into fragments. Every fragment starts with a 5-byte fragment header:

| byte | contents |
|---|---|
| 0 | the prefix byte, exactly `1` |
| 1-2 | `sequence` of the whole packet, low byte first |
| 3 | `fragment_id`, 0-based |
| 4 | `num_fragments - 1` |

Fragment 0 alone carries, straight after its fragment header, the packet header of the whole packet: the bytes the packet-header unit's `write(sequence, ack, ack_bits)` gives (the packet-header unit is supplied at BASE). Then comes the fragment's data.

**Splitting** `split(sequence, ack, ack_bits, payload, fragment_size)`: the payload is at least 1 byte; `num_fragments = ceil(len(payload) / fragment_size)`, and the caller guarantees it is at most 256. Fragment `i` (for `i` from 0 to `num_fragments - 1`) is the fragment header (`1`, `sequence`, `i`, `num_fragments - 1`), then for `i = 0` the packet header, then payload bytes `i * fragment_size` up to (not including) `min((i + 1) * fragment_size, len(payload))`. Every fragment but the last carries exactly `fragment_size` data bytes; the last carries the rest.

**Reading** `read(packet, max_fragments, fragment_size)` returns `(fragment_id, num_fragments, fragment_bytes, sequence, ack, ack_bits)` or rejects. With `n` the packet length:

1. If `n < 5`, reject.
2. If byte 0 is not exactly `1`, reject.
3. `sequence` is bytes 1 and 2 (low byte first), `fragment_id` is byte 3, `num_fragments` is byte 4 plus one.
4. If `num_fragments > max_fragments`, reject.
5. If `fragment_id >= num_fragments`, reject.
6. `fragment_bytes = n - 5`, `ack = 0`, `ack_bits = 0`.
7. If `fragment_id == 0`, read a packet header (the packet-header unit's `read`, which returns `(sequence, ack, ack_bits, consumed)` or rejects) from the bytes after the fragment header:
   - if that read rejects, reject;
   - if its `sequence` differs from the fragment header's `sequence`, reject;
   - write the header it read again with `write(sequence, ack, ack_bits)`; if those bytes are not identical to the `consumed` bytes the read took, reject (a non-canonical embedded header);
   - otherwise take `ack` and `ack_bits` from it and set `fragment_bytes = n - 5 - consumed`.
8. If `fragment_bytes > fragment_size`, reject.
9. If `fragment_id != num_fragments - 1` and `fragment_bytes != fragment_size`, reject.

A fragment other than fragment 0 reports `ack = 0` and `ack_bits = 0`. A last fragment may carry 0 data bytes.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`src/packet-header.js` (packet-header):

```js
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.
// The regular packet header: prefix byte, sequence, ack and ackBits.

export const MAX_PACKET_HEADER_BYTES = 9;

/** The standard's write: the header bytes (4 to 9 of them) as a Uint8Array. */
export function writePacketHeader(sequence, ack, ackBits) {
  throw new Error('not implemented');
}

/** The standard's read: { sequence, ack, ackBits, consumed } read from a Uint8Array, or null to reject. */
export function readPacketHeader(data) {
  throw new Error('not implemented');
}
```

## THE INTERFACE

This is `src/fragment.js` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```js
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.
// Fragment headers: splitting a packet into fragments and reading one back.
import { readPacketHeader, writePacketHeader } from './packet-header.js'; // supplied at BASE

export const FRAGMENT_HEADER_BYTES = 5;

/** The standard's split: every fragment of the packet, in order, as Uint8Arrays. */
export function splitPacket(sequence, ack, ackBits, payload, fragmentSize) {
  throw new Error('not implemented');
}

/** The standard's read: { fragmentId, numFragments, fragmentBytes, sequence, ack, ackBits }, or null to reject. */
export function readFragmentHeader(data, maxFragments, fragmentSize) {
  throw new Error('not implemented');
}
```

- The tree is ES modules (`package.json` has `"type": "module"`); modules import each other with relative paths such as `import { greaterThan } from './sequence.js';`.
- Byte strings are `Uint8Array`. 32-bit `ackBits` values are unsigned: use `>>> 0` after bitwise operations, which yield signed 32-bit results.
- `check.sh` runs `node tests/run.js <unit> <vector file>` from the root of the tree.

## PUBLIC VECTORS

`vectors/fragment-header.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token. Byte strings are lowercase hex; `-` is an empty byte string.

| request | calls | reply |
|---|---|---|
| `split S A B FSIZE PAYLOAD` | `split(S, A, B, payload, FSIZE)` on the bytes `PAYLOAD` | every fragment, in order, each as hex, separated by single spaces |
| `read MAXF FSIZE HEX` | `read(packet, MAXF, FSIZE)` on the bytes `HEX` | `FRAGMENT_ID NUM_FRAGMENTS FRAGMENT_BYTES SEQUENCE ACK ACK_BITS`, decimal, or `reject` |

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Node.js 20 or newer, ES modules, no npm packages. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
