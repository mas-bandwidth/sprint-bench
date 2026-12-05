---
language: c2
library: reliable
unit: endpoint
slot: port-reliable-endpoint
base: fdfc5d5c826f34ea0242b0c91573eb849d901668
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable-c2-endpoint-r2
revision: 2
owned: src/endpoint.c
base_files_sha256: 9962c9560e86b758d58219b383e80ca2fed7cc3f2fa08be2988b32fb1f412245
cases_sha256: 2914def94daacd292ef26d41889e76beae38f3aa916153ff0ad2fb01cb05cc75
---
tier: pro
BASE: fdfc5d5c826f34ea0242b0c91573eb849d901668
PATHS: src/endpoint.c
NEEDS: none
TEST: sh check.sh endpoint vectors/endpoint.vec
DONE-WHEN: sh check.sh endpoint vectors/endpoint.vec
TAGS: lang=c2 port=reliable unit=endpoint surface=port base_sha=fdfc5d5c826f34ea0242b0c91573eb849d901668

# C reliable endpoint acknowledgement admission

Implement the receive-side acknowledgement step in `src/endpoint.c`. The caller has decoded a packet header and accepted its payload. It supplies the header's 16-bit acknowledgement number and 32-bit acknowledgement mask, a record of sent packets, and its pending notification queue. Your function updates the records and appends newly acknowledged sequences to that queue.

`include/reliable/endpoint.h` declares the C11 entry point:

```c
size_t rel_endpoint_collect_acks(rel_sequence_buffer *sent, uint16_t ack, uint32_t ack_bits,
                                 uint16_t *pending, size_t used, size_t capacity);
```

The sequence buffer contains `rel_sent_packet` values. Each has a Boolean `acked` field. Use `rel_sequence_buffer_find(sent, sequence)` from the supplied `include/reliable/sequence_buffer.h` to obtain a writable record or `NULL` when the sequence is absent. The sequence buffer owns these records.

Process set bits from bit 0 through bit 31. Bit `i` names `(ack - i) modulo 65536`. When that sequence is present, its `acked` flag is false, and a queue slot is available, append the sequence and set its flag to true. All other records retain their prior state. In particular, when the queue fills, every waiting sequence that could not be appended stays eligible for a later call. A zero mask changes nothing.

The caller provides valid pointers and `0 <= used <= capacity`. The first `used` queue entries already belong to earlier calls. Return the new queue length. Write only the elements appended by this call. The prefix and the remaining unused elements keep their original contents. The caller may later clear the queue by resetting its length to zero. Previously acknowledged records remain acknowledged until the caller replaces or evicts them in the sent buffer. The function neither allocates storage nor retains caller pointers.

For example, with sent sequences 1, 2 and 3 waiting and an empty two-slot queue, `ack=3, ack_bits=5` appends 3 then 1. A subsequent acknowledgement for 2 leaves it waiting because the queue is full. Once the caller clears the queue, `ack=3, ack_bits=7` appends only 2. Acknowledgement 0 with bits 0 and 1 set names 0 and 65535, in that order.

### Pinned harness

The supplied sequence and sequence-buffer units handle wraparound, slot reuse and lookup. The runner owns all fixture state. `new S C` creates a sequence buffer of requested size S and an empty queue of capacity C (0 through 64 in this driver). `sent SEQ` inserts a waiting record, `state SEQ` observes its state, and `clear` resets the queue length. `ack A MASK` calls your entry point with decimal arguments and prints the resulting count followed by the ordered queue entries. Calls in a vector file share state until the next `new`.

The BASE module is:

```c
/* Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
   BSD 3-Clause licence: see LICENCE-reliable at the root of this tree. */
#include "reliable/endpoint.h"
#include "reliable/unimplemented.h"

size_t rel_endpoint_collect_acks(rel_sequence_buffer *sent, uint16_t ack, uint32_t ack_bits,
                                 uint16_t *pending, size_t used, size_t capacity)
{
    rel_unimplemented(__func__);
}
```

Keep the licence header. Edit only `src/endpoint.c`. Run `sh check.sh endpoint vectors/endpoint.vec`, which compiles the C sources with `cc -std=c11 -O1 -Wall -Werror` and runs the checked-in vectors. Report the edited file and the gate result.
