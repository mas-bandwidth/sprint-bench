---
language: c2
library: reliable
unit: endpoint
slot: port-reliable-endpoint
base: 55b7bcfa3843daaadecd5104b9f1db7c98f0b167
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable
revision: 1
owned: src/endpoint.c
base_files_sha256: 7b7346a05770ab95882c6a0fddc824ad53213f4247eb703a8311fc30106816ab
cases_sha256: 6251711835fecd534648f114e31a80385f070bb3b01f3c2162abf9ab78b8125c
---
tier: pro
BASE: 55b7bcfa3843daaadecd5104b9f1db7c98f0b167
PATHS: src/endpoint.c
NEEDS: none
TEST: sh check.sh endpoint vectors/endpoint.vec
DONE-WHEN: sh check.sh endpoint vectors/endpoint.vec
TAGS: lang=c2 port=reliable unit=endpoint surface=port base_sha=55b7bcfa3843daaadecd5104b9f1db7c98f0b167

# reliable port, unit endpoint, in C

## THE REPOSITORY

The tree at BASE is a C port of `reliable`, a C library (mas-bandwidth/reliable, BSD 3-Clause) that adds packet acknowledgment, fragmentation and reassembly on top of an unreliable datagram transport. The port is built one unit at a time, and this card is one unit: the endpoint: send, receive, acks and statistics. The units it builds on are already ported at BASE: `src/sequence.c` (sequence), `src/sequence_buffer.c` (sequence-buffer), `src/packet_header.c` (packet-header), `src/fragment_header.c` (fragment-header), `src/fragment_reassembly.c` (fragment-reassembly), `src/rtt_stats.c` (rtt-stats). Use them as they are; do not edit them. Edit only `src/endpoint.c`.

- `src/endpoint.c`: the file you write. At BASE every function in it fails.
- `src/sequence.c`: the sequence unit, complete.
- `src/sequence_buffer.c`: the sequence-buffer unit, complete.
- `src/packet_header.c`: the packet-header unit, complete.
- `src/fragment_header.c`: the fragment-header unit, complete.
- `src/fragment_reassembly.c`: the fragment-reassembly unit, complete.
- `src/rtt_stats.c`: the rtt-stats unit, complete.
- `tests/driver_endpoint.c`: the driver that turns each vector line into calls on your code. Do not edit it.
- `include/reliable/endpoint.h`: the public declarations `src/endpoint.c` implements (types, constants and prototypes). Do not edit it. `include/reliable/` holds the header of every unit.
- `include/reliable/unimplemented.h`: `rel_unimplemented`, which the BASE stubs call. Do not edit it.
- `tests/run.c` and `tests/runner.h`: the vector runner. Do not edit them.
- `vectors/endpoint.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENCE-reliable`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

An endpoint is one side of a connection over an unreliable datagram transport. It numbers the packets it sends, tells the far end which packets it has received (the header's `ack` and `ack_bits`), learns which of its own packets arrived from the headers it receives, fragments and reassembles large packets, and keeps statistics. It never retransmits. The units it builds on are supplied at BASE: the sequence comparisons, the sequence buffer, the packet header, the fragment header, the reassembler and the RTT statistics.

The endpoint has no clock and no socket of its own. Time is a number of seconds the caller passes in; packets leave through a **transmit** callback and arrive when the caller calls **receive**; each received packet is offered to a **process** callback, which returns whether the application accepted it. Where the language can store functions, the callbacks are given to `create`, as `create(config, time, transmit, process)` below; where it cannot, `create(config, time)` takes no callbacks and THE INTERFACE passes `transmit` to each `send` and both `transmit` and `process` to each `receive` (or as many as that call uses), with the same meaning. The sequence buffer's operations (`insert`, `find`, `remove`, `advance`, ...) are called by the names the sequence-buffer file declares, which may differ in a language that reserves a name (for example `insert_entry`).

### Configuration

| field | meaning |
|---|---|
| `max_packet_size` | the largest payload that can be sent or received, in bytes |
| `fragment_above` | payloads longer than this are sent as fragments |
| `max_fragments` | the most fragments one packet may have (at most 256) |
| `fragment_size` | data bytes per fragment |
| `ack_buffer_size` | how many acks are kept between calls to `clear_acks` |
| `sent_packets_buffer_size` | sequence buffer size for packets sent |
| `received_packets_buffer_size` | sequence buffer size for packets received |
| `fragment_reassembly_buffer_size` | the reassembler's buffer size |
| `rtt_smoothing_factor` | the factor for `smooth_rtt` |
| `rtt_history_size` | the number of RTT history slots |
| `packet_loss_smoothing_factor` | the factor for packet-loss `smooth` |
| `bandwidth_smoothing_factor` | the factor for the three bandwidth `smooth`s |
| `packet_header_size` | bytes of transport overhead counted per packet, for bandwidth only |

**create(config, time, transmit, process)** refuses the configuration (returning the interface's "no endpoint" value, in Python `None`) when any of these holds, and otherwise returns the endpoint:

1. `max_packet_size <= 0`, `fragment_above <= 0` or `fragment_size <= 0`;
2. `max_fragments < 1` or `max_fragments > 256`;
3. any of `ack_buffer_size`, the three buffer sizes or `rtt_history_size` is `<= 0`;
4. any of `sent_packets_buffer_size`, `received_packets_buffer_size` and `fragment_reassembly_buffer_size` is above 16384;
5. `fragment_above > max_packet_size`;
6. `max_fragments <= (max_packet_size - 1) / fragment_size`, with integer (truncating) division: the fragments cannot cover the largest packet;
7. `max_fragments * fragment_size > 2147483647 - 9`, or `max_packet_size > 2147483647 - 9 - 5`;
8. `packet_header_size < 0`, or `packet_header_size + max_packet_size + 9 + 5 > 2147483647`;
9. any of the three smoothing factors is not within 0 to 1 inclusive (a NaN is refused too).

A new endpoint has: `time` as given; the next send sequence 0; the smoothed RTT, the six RTT statistics, packet loss and the three bandwidths all 0; no acks; eleven counters at 0; `rtt_history_size` history slots all empty (-1); and three buffers:

- the **sent-packets buffer**, a sequence buffer created with `sent_packets_buffer_size`, whose values hold a send time, packet bytes and an acked flag;
- the **received-packets buffer**, a sequence buffer created with `received_packets_buffer_size`, whose values hold a receive time and packet bytes;
- the **reassembler**, created with `fragment_reassembly_buffer_size`, `max_fragments` and `fragment_size`.

An entry is "found" in a sequence buffer when its `find` returns a value (not none). The units used here return: the packet-header `read` gives `(sequence, ack, ack_bits, consumed)` or rejects; the fragment `read` gives `(fragment_id, num_fragments, fragment_bytes, sequence, ack, ack_bits)` or rejects (so the fragment's `sequence` is its fourth value); `stats` gives `(rtt_min, rtt_max, rtt_avg, jitter_avg_vs_min, jitter_max_vs_min, jitter_stddev_vs_avg)` and treats history entries below 0 as empty.

The counters, by index: 0 packets sent, 1 packets received, 2 packets acked, 3 packets stale, 4 packets invalid, 5 packets too large to send, 6 packets too large to receive, 7 fragments sent, 8 fragments received, 9 fragments invalid, 10 packets duplicate.

### send(payload)

`L` is the payload's length. An empty payload (`L = 0`) is sent like any other short payload: a packet that is the header alone. (The reference asserts against it in debug builds; its release build, which the vectors follow, behaves as described here.)

1. If `L > max_packet_size`, add 1 to counter 5 and stop; nothing is transmitted.
2. Take `seq` as the next send sequence and advance that by one (mod 65536).
3. Get `(ack, ack_bits)` from the received-packets buffer's `generate_ack_bits()`.
4. `insert(seq, ...)` into the sent-packets buffer (it cannot refuse here: `seq` is the newest sequence) an entry with the current `time`, packet bytes `packet_header_size + L`, and acked false.
5. If `L <= fragment_above`, transmit one packet: `write(seq, ack, ack_bits)` followed by the payload. Otherwise transmit, in order, each fragment of `split(seq, ack, ack_bits, payload, fragment_size)`, adding 1 to counter 7 per fragment.
6. Add 1 to counter 0.

### receive(packet)

`n` is the packet length. Steps 1 and 2 apply to every packet, regular or fragment, before step 3 or 4.

1. If `n == 0`, add 1 to counter 4 and stop.
2. If `n > max_packet_size + 9 + 5`, add 1 to counter 6 and stop.
3. If bit 0 of byte 0 is clear, it is a regular packet:
   1. Add 1 to counter 1.
   2. Read the packet header. If the read rejects, add 1 to counter 4 and stop.
   3. The payload is the rest of the packet. If it is longer than `max_packet_size`, add 1 to counter 6 and stop. (Step 2 allows up to 14 bytes above `max_packet_size` for headers, and a regular header is 4 to 9 bytes, so a packet in that margin can still carry a payload that is too long; this step catches it.)
   4. If the received-packets buffer's `test_insert(sequence)` is false, add 1 to counter 3 and stop.
   5. If the received-packets buffer `exists(sequence)`, add 1 to counter 10 and stop.
   6. Offer `(sequence, payload)` to the process callback. If it returns false, stop: nothing is recorded and the header's acks are ignored.
   7. `insert(sequence, ...)` into the received-packets buffer (it cannot refuse here: step 4 checked `test_insert`) an entry with the current `time` and packet bytes `packet_header_size + n`, and `advance(sequence)` the reassembler.
   8. For `i` from 0 to 31, if bit `i` of `ack_bits` is set: let `a = (ack - i) mod 65536` and look up `a` in the sent-packets buffer. If the entry exists and is not yet acked, then if fewer than `ack_buffer_size` acks are held: append `a` to the acks, add 1 to counter 2, mark the entry acked, compute `rtt = (time - entry time) * 1000` (milliseconds; 0 if negative), store it in history slot `a mod rtt_history_size`, and set the endpoint's smoothed RTT to `smooth_rtt(current smoothed RTT, rtt, rtt_smoothing_factor)`. If the acks are full, do nothing for that sequence (it stays unacked).
4. Otherwise it is a fragment:
   1. Read the fragment header with `max_fragments` and `fragment_size`. If it rejects, add 1 to counter 9 and stop.
   2. If the received-packets buffer `exists(sequence)`, stop: the whole packet has already been received.
   3. Give the packet to the reassembler's `receive`, which returns a status (`invalid`, `duplicate`, `stored` or `complete`) and, for `complete`, the reassembled packet. On `invalid`, add 1 to counter 9 and stop; on `duplicate`, stop.
   4. On `stored` or `complete`, `advance(sequence)` the received-packets buffer.
   5. On `complete` only, receive the reassembled packet as a whole: run this whole procedure from step 1 on it, with `n` the reassembled packet's length (header plus payload), so it is counted, checked and offered like any regular packet.
   6. On `stored` or `complete`, add 1 to counter 8. For `complete` this happens after step 5 has finished.

### update(time)

Set `time`. Then:

1. Compute `stats` over the RTT history and keep the six results (the smoothed RTT is not touched here).
2. **Packet loss.** With `S` the sent-packets buffer's `sequence` field (one past the newest sequence it holds) and `C = sent_packets_buffer_size` (the configured size, not the rounded slot count), look at the `C / 2` (integer division) sequences `(S - C + k) mod 65536` for `k` from 0 to `C / 2 - 1`. Of those found in the sent-packets buffer, count the sent and the not-yet-acked. If any were sent, `loss = not_acked / sent * 100` and packet loss becomes `smooth(packet_loss, loss, packet_loss_smoothing_factor)`; if none were, packet loss becomes 0.
3. **Bandwidth**, three times: sent (sent-packets buffer, all entries found), acked (sent-packets buffer, acked entries only) and received (received-packets buffer, with `C = received_packets_buffer_size`), each over the same `C / 2` sequences of its own buffer. Sum the packet bytes of the entries counted. Track `earliest` starting from `3.4028234663852886e38` (the largest 32-bit float) and `latest` starting from `0`, lowering `earliest` to each counted entry's time below it and raising `latest` to each time above it, so `latest` is never below 0 even when every time is negative. If `earliest` is no longer `3.4028234663852886e38` and `latest > earliest`, `kbps = bytes / (latest - earliest) * 8 / 1000` and that bandwidth becomes `smooth(bandwidth, kbps, bandwidth_smoothing_factor)`. Otherwise it keeps its value.

### The rest

- **acks()**: the acked sequences held, oldest first. **clear_acks()** empties them.
- **counters()**: the eleven counters. **next_sequence()**: the next send sequence.
- The getters for RTT, the six RTT statistics, packet loss and the three bandwidths (sent, received, acked) return the current values.
- **reset()**: no acks, next send sequence 0, the smoothed RTT, the six RTT statistics, packet loss and the three bandwidths all 0, every counter 0, every history slot empty, the sent and received buffers `reset()`, and the reassembler `reset()`. The configuration and `time` are kept.

Floating-point results are compared within `0.001 * max(1, |expected|)`; 64-bit arithmetic is fine.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`src/sequence.c` (sequence):

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
/* Wrapping comparison of 16-bit sequence numbers. Implements include/reliable/sequence.h. */
#include "reliable/sequence.h"
#include "reliable/unimplemented.h"

/* True when s1 is newer than s2 in wrapping order (the standard's greater_than). */
bool rel_sequence_greater_than(uint16_t s1, uint16_t s2)
{
    rel_unimplemented(__func__);
}

/* rel_sequence_greater_than(s2, s1). */
bool rel_sequence_less_than(uint16_t s1, uint16_t s2)
{
    rel_unimplemented(__func__);
}
```

`src/sequence_buffer.c` (sequence-buffer):

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
/* A ring of slots indexed by 16-bit sequence number. Implements include/reliable/sequence_buffer.h.
   Each slot is empty or holds a stored sequence and a value of exactly value_size bytes, the size
   given to rel_sequence_buffer_create. */
#include "reliable/sequence.h" /* supplied at BASE */
#include "reliable/sequence_buffer.h"
#include "reliable/unimplemented.h"

/* Opaque in the header: define the fields you need. */
struct rel_sequence_buffer {
    int unused;
};

/* A new buffer for requested (1 to 16384) slots, rounded up to N, the next power of two; every
   slot empty and sequence 0. value_size is at least 1. NULL only when memory runs out. */
rel_sequence_buffer *rel_sequence_buffer_create(int requested, size_t value_size)
{
    rel_unimplemented(__func__);
}

/* Frees the buffer. NULL is allowed. */
void rel_sequence_buffer_destroy(rel_sequence_buffer *buffer)
{
    rel_unimplemented(__func__);
}

/* Stores sequence and a copy of the value_size bytes at value (all zero bytes when value is
   NULL); false (and no change) when the sequence is stale. */
bool rel_sequence_buffer_insert(rel_sequence_buffer *buffer, uint16_t sequence, const void *value)
{
    rel_unimplemented(__func__);
}

/* Advances first, then refuses a stale sequence; false (and no change) when refused. The value
   is copied as for insert. */
bool rel_sequence_buffer_insert_evict(rel_sequence_buffer *buffer, uint16_t sequence, const void *value)
{
    rel_unimplemented(__func__);
}

void rel_sequence_buffer_advance(rel_sequence_buffer *buffer, uint16_t sequence)
{
    rel_unimplemented(__func__);
}

void rel_sequence_buffer_remove(rel_sequence_buffer *buffer, uint16_t sequence)
{
    rel_unimplemented(__func__);
}

bool rel_sequence_buffer_exists(const rel_sequence_buffer *buffer, uint16_t sequence)
{
    rel_unimplemented(__func__);
}

/* The stored value's value_size bytes, writable in place, or NULL when exists(sequence) is
   false. The pointer stays valid until the buffer is destroyed; the bytes it points to change
   when that slot is stored again. */
void *rel_sequence_buffer_find(rel_sequence_buffer *buffer, uint16_t sequence)
{
    rel_unimplemented(__func__);
}

bool rel_sequence_buffer_test_insert(const rel_sequence_buffer *buffer, uint16_t sequence)
{
    rel_unimplemented(__func__);
}

/* Writes ack and ack_bits. */
void rel_sequence_buffer_generate_ack_bits(const rel_sequence_buffer *buffer, uint16_t *ack, uint32_t *ack_bits)
{
    rel_unimplemented(__func__);
}

void rel_sequence_buffer_reset(rel_sequence_buffer *buffer)
{
    rel_unimplemented(__func__);
}

/* One past the newest sequence taken in (the vectors' next). */
uint16_t rel_sequence_buffer_sequence(const rel_sequence_buffer *buffer)
{
    rel_unimplemented(__func__);
}

/* N, the slot count after rounding up (the vectors' new). */
int rel_sequence_buffer_num_entries(const rel_sequence_buffer *buffer)
{
    rel_unimplemented(__func__);
}
```

`src/packet_header.c` (packet-header):

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
/* The regular packet header: prefix byte, sequence, ack and ack_bits. Implements
   include/reliable/packet_header.h, which declares REL_MAX_PACKET_HEADER_BYTES (9) and
   typedef struct rel_packet_header { uint16_t sequence; uint16_t ack; uint32_t ack_bits; }. */
#include "reliable/packet_header.h"
#include "reliable/unimplemented.h"

/* Writes the header bytes (4 to 9 of them) to out and returns how many. */
size_t rel_packet_header_write(uint8_t out[REL_MAX_PACKET_HEADER_BYTES], uint16_t sequence, uint16_t ack, uint32_t ack_bits)
{
    rel_unimplemented(__func__);
}

/* Reads a header from the n bytes at data: true with *header and *consumed (the header's length
   in bytes) filled in, or false to reject (then *header and *consumed are unspecified). */
bool rel_packet_header_read(const uint8_t *data, size_t n, rel_packet_header *header, size_t *consumed)
{
    rel_unimplemented(__func__);
}
```

`src/fragment_header.c` (fragment-header):

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
/* Fragment headers: splitting a packet into fragments and reading one back. Implements
   include/reliable/fragment_header.h, which declares REL_FRAGMENT_HEADER_BYTES (5),
   REL_MAX_FRAGMENTS (256), REL_FRAGMENT_SPLIT_BYTES(payload_bytes, fragment_size) and
   typedef struct rel_fragment_header { int fragment_id; int num_fragments; int fragment_bytes;
   uint16_t sequence; uint16_t ack; uint32_t ack_bits; }. */
#include "reliable/fragment_header.h"
#include "reliable/packet_header.h" /* supplied at BASE */
#include "reliable/unimplemented.h"

/* Splits the payload (payload_bytes >= 1, at most 256 fragments) into fragments of fragment_size
   data bytes. Writes the fragments back to back into out, which holds at least
   REL_FRAGMENT_SPLIT_BYTES(payload_bytes, fragment_size) bytes, and the length of fragment i to
   lengths[i]. Returns the number of fragments. */
int rel_fragment_split(uint16_t sequence, uint16_t ack, uint32_t ack_bits, const uint8_t *payload, size_t payload_bytes,
                       int fragment_size, uint8_t *out, size_t lengths[REL_MAX_FRAGMENTS])
{
    rel_unimplemented(__func__);
}

/* Reads the fragment header of the n bytes at data: true with *header filled in, or false to
   reject (then *header is unspecified). */
bool rel_fragment_header_read(const uint8_t *data, size_t n, int max_fragments, int fragment_size, rel_fragment_header *header)
{
    rel_unimplemented(__func__);
}
```

`src/fragment_reassembly.c` (fragment-reassembly):

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
/* Reassembly of fragmented packets. Implements include/reliable/fragment_reassembly.h, which
   declares typedef enum rel_reassembly_status { REL_REASSEMBLY_INVALID, REL_REASSEMBLY_DUPLICATE,
   REL_REASSEMBLY_STORED, REL_REASSEMBLY_COMPLETE }. */
#include "reliable/fragment_header.h" /* supplied at BASE */
#include "reliable/fragment_reassembly.h"
#include "reliable/packet_header.h" /* supplied at BASE */
#include "reliable/sequence_buffer.h" /* supplied at BASE */
#include "reliable/unimplemented.h"

/* Opaque in the header: define the fields you need. */
struct rel_reassembler {
    int unused;
};

/* A new reassembler: buffer_size 1 to 16384, max_fragments 1 to 256, fragment_size >= 1. NULL
   only when memory runs out. */
rel_reassembler *rel_reassembler_create(int buffer_size, int max_fragments, int fragment_size)
{
    rel_unimplemented(__func__);
}

/* Frees the reassembler. NULL is allowed. */
void rel_reassembler_destroy(rel_reassembler *reassembler)
{
    rel_unimplemented(__func__);
}

/* Takes in the n-byte fragment at packet. On REL_REASSEMBLY_COMPLETE, *packet_out points to the
   reassembled packet and *packet_bytes is its length; that memory belongs to the reassembler and
   stays valid until its next receive, reset or destroy. On any other status *packet_out and
   *packet_bytes are unspecified. */
rel_reassembly_status rel_reassembler_receive(rel_reassembler *reassembler, const uint8_t *packet, size_t n,
                                              const uint8_t **packet_out, size_t *packet_bytes)
{
    rel_unimplemented(__func__);
}

void rel_reassembler_advance(rel_reassembler *reassembler, uint16_t sequence)
{
    rel_unimplemented(__func__);
}

void rel_reassembler_reset(rel_reassembler *reassembler)
{
    rel_unimplemented(__func__);
}
```

`src/rtt_stats.c` (rtt-stats):

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
/* RTT statistics and the smoothing rules. Implements include/reliable/rtt_stats.h, which declares
   typedef struct rel_rtt_stats { double rtt_min, rtt_max, rtt_avg, jitter_avg_vs_min,
   jitter_max_vs_min, jitter_stddev_vs_avg; } (each a separate double field, in that order). */
#include "reliable/rtt_stats.h"
#include "reliable/unimplemented.h"

/* The six statistics over the n entries of history (an entry below 0 is an empty slot). */
rel_rtt_stats rel_rtt_stats_compute(const double *history, size_t n)
{
    rel_unimplemented(__func__);
}

double rel_smooth_rtt(double current, double sample, double factor)
{
    rel_unimplemented(__func__);
}

double rel_smooth(double current, double sample, double factor)
{
    rel_unimplemented(__func__);
}
```

## THE INTERFACE

This is `src/endpoint.c` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
/* A reliable endpoint: acks, fragmentation, reassembly and statistics over a caller's transport.
   Implements include/reliable/endpoint.h, which declares:
   - the counter indices REL_COUNTER_PACKETS_SENT (0), REL_COUNTER_PACKETS_RECEIVED (1),
     REL_COUNTER_PACKETS_ACKED (2), REL_COUNTER_PACKETS_STALE (3), REL_COUNTER_PACKETS_INVALID (4),
     REL_COUNTER_PACKETS_TOO_LARGE_TO_SEND (5), REL_COUNTER_PACKETS_TOO_LARGE_TO_RECEIVE (6),
     REL_COUNTER_FRAGMENTS_SENT (7), REL_COUNTER_FRAGMENTS_RECEIVED (8),
     REL_COUNTER_FRAGMENTS_INVALID (9), REL_COUNTER_PACKETS_DUPLICATE (10), and REL_NUM_COUNTERS (11);
   - typedef struct rel_config with the fields of rel_config_default below: the three smoothing
     factors are double, every other field is int;
   - typedef void (*rel_transmit_fn)(void *context, const uint8_t *packet, size_t n): called with
     each packet the endpoint transmits (the bytes are valid during the call);
   - typedef bool (*rel_process_fn)(void *context, uint16_t sequence, const uint8_t *payload,
     size_t n): offered each received packet's payload (valid during the call); returns whether the
     application accepted it. */
#include "reliable/endpoint.h"
#include "reliable/fragment_header.h" /* supplied at BASE */
#include "reliable/fragment_reassembly.h" /* supplied at BASE */
#include "reliable/packet_header.h" /* supplied at BASE */
#include "reliable/rtt_stats.h" /* supplied at BASE */
#include "reliable/sequence_buffer.h" /* supplied at BASE */
#include "reliable/unimplemented.h"

/* The default configuration; the caller overrides fields. Complete as it is. */
rel_config rel_config_default(void)
{
    rel_config c;
    c.max_packet_size = 16 * 1024;
    c.fragment_above = 1024;
    c.max_fragments = 16;
    c.fragment_size = 1024;
    c.ack_buffer_size = 256;
    c.sent_packets_buffer_size = 256;
    c.received_packets_buffer_size = 256;
    c.fragment_reassembly_buffer_size = 64;
    c.rtt_smoothing_factor = 0.0025;
    c.rtt_history_size = 512;
    c.packet_loss_smoothing_factor = 0.1;
    c.bandwidth_smoothing_factor = 0.1;
    c.packet_header_size = 28;
    return c;
}

/* Opaque in the header: define the fields you need. */
struct rel_endpoint {
    int unused;
};

/* A new endpoint with a copy of *config, or NULL when the configuration is refused (or memory
   runs out). context is passed to every transmit and process call. */
rel_endpoint *rel_endpoint_create(const rel_config *config, double time, rel_transmit_fn transmit, rel_process_fn process,
                                  void *context)
{
    rel_unimplemented(__func__);
}

/* Frees the endpoint. NULL is allowed. */
void rel_endpoint_destroy(rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

/* payload_bytes may be 0: an empty payload is sent as one header-only packet. */
void rel_endpoint_send(rel_endpoint *endpoint, const uint8_t *payload, size_t payload_bytes)
{
    rel_unimplemented(__func__);
}

void rel_endpoint_receive(rel_endpoint *endpoint, const uint8_t *packet, size_t n)
{
    rel_unimplemented(__func__);
}

void rel_endpoint_update(rel_endpoint *endpoint, double time)
{
    rel_unimplemented(__func__);
}

/* The number of acked sequences held; *acks points to them, oldest first, valid until the next
   call that changes the endpoint. */
size_t rel_endpoint_acks(const rel_endpoint *endpoint, const uint16_t **acks)
{
    rel_unimplemented(__func__);
}

void rel_endpoint_clear_acks(rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

/* The REL_NUM_COUNTERS counters, indexed by the REL_COUNTER_* constants, valid until the next
   call that changes the endpoint. */
const uint64_t *rel_endpoint_counters(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

uint16_t rel_endpoint_next_sequence(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

void rel_endpoint_reset(rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_rtt(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_rtt_min(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_rtt_max(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_rtt_avg(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_jitter_avg_vs_min_rtt(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_jitter_max_vs_min_rtt(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_jitter_stddev_vs_avg_rtt(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

double rel_endpoint_packet_loss(const rel_endpoint *endpoint)
{
    rel_unimplemented(__func__);
}

/* Writes the three bandwidths in kbps. */
void rel_endpoint_bandwidth(const rel_endpoint *endpoint, double *sent_kbps, double *received_kbps, double *acked_kbps)
{
    rel_unimplemented(__func__);
}
```

- `check.sh` compiles `tests/run.c`, the unit's driver and every `src/*.c` present with `cc -std=c11 -O1 -Wall -Werror -Iinclude ... -lm` into a temporary directory and runs the result over the vector file. A warning is a build failure.
- Every source includes headers as `#include "reliable/<unit>.h"` (the include path is `include/`). Each `.c` file implements the prototypes of its header; give private helpers `static` linkage.
- The handle types (`rel_sequence_buffer`, `rel_reassembler`, `rel_endpoint`) are opaque in the headers: their `struct` is defined in the `.c` file that implements them, which may hold any fields.
- The sequence buffer stores a fixed number of bytes per slot (`value_size`, given to `rel_sequence_buffer_create`): `insert` copies that many bytes in and `find` returns a pointer to the slot's bytes, so a caller may store a struct and update it in place. The slot of sequence `s` is `s mod N` (N from `rel_sequence_buffer_num_entries`). A value of variable size, such as the reassembler's payload under reassembly, cannot live in the slot: keep it outside the buffer (for example per-slot storage indexed by `sequence mod N`, reused or freed when that slot is emptied or replaced), so that `advance`, `remove` and `reset` emptying a slot leak nothing.
- `rel_unimplemented` never returns: in the runner it abandons the current vector line, which then counts as failed.
- The build compiler is GCC: `-Wall` includes `-Wmisleading-indentation`, so two statements on one line after an unbraced `if` or `for` fail the build.

## PUBLIC VECTORS

`vectors/endpoint.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token. Byte strings are lowercase hex; `-` is an empty byte string. Reply numbers are compared with a tolerance: any value within `0.001 * max(1, |expected|)` of the expected number matches (the expected tokens are written with a leading `~`). A `new` request makes a fresh object, and every later request acts on it until the next `new`.

The driver keeps one endpoint, a fake transport (a list collecting every packet the endpoint transmits) and a fake application (the process callback records what it is offered and answers with a flag, true unless an `accept` request set it false).

| request | calls | reply |
|---|---|---|
| `new TIME MAX_PACKET_SIZE FRAGMENT_ABOVE MAX_FRAGMENTS FRAGMENT_SIZE ACK_BUFFER_SIZE SENT_SIZE RECEIVED_SIZE REASSEMBLY_SIZE RTT_SMOOTHING RTT_HISTORY LOSS_SMOOTHING BANDWIDTH_SMOOTHING PACKET_HEADER_SIZE` | `create(config, TIME, transmit, process)` with those fields (`SENT_SIZE` is `sent_packets_buffer_size`, `RECEIVED_SIZE` `received_packets_buffer_size`, `REASSEMBLY_SIZE` `fragment_reassembly_buffer_size`, `RTT_HISTORY` `rtt_history_size`); it resets the application's flag to true | `ok`, or `invalid` when create refuses (no other request follows until the next `new`) |
| `send HEX` | `send(payload)` on the bytes `HEX` (`-` is an empty payload) | every packet transmitted during the call, in order, as hex separated by spaces, or `none` |
| `receive HEX` | `receive(packet)` | `process SEQUENCE PAYLOAD` with the sequence and payload the process callback was last offered during the call (payload hex, `-` if empty), or `-` if it was not called |
| `update TIME` | `update(TIME)` | `ok` |
| `acks` | `acks()` | the sequences, decimal, oldest first, or `-` |
| `clear_acks` | `clear_acks()` | `ok` |
| `counters` | `counters()` | the eleven counters, decimal, in index order |
| `stats` | the getters | `RTT RTT_MIN RTT_MAX RTT_AVG JITTER_AVG_VS_MIN JITTER_MAX_VS_MIN JITTER_STDDEV_VS_AVG PACKET_LOSS SENT_KBPS RECEIVED_KBPS ACKED_KBPS` |
| `next` | `next_sequence()` | decimal |
| `reset` | `reset()` | `ok` |
| `accept true` / `accept false` | sets the application's answer for later process calls | `ok` |
| `skip N` | `send` of the one-byte payload `07`, `N` times, discarding what is transmitted | `ok` |

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: C11 built with `cc -std=c11 -O1 -Wall -Werror`, the C standard library and libm only. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
