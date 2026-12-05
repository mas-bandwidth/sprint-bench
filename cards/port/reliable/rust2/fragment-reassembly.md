---
language: rust2
library: reliable
unit: fragment-reassembly
slot: port-reliable-fragment-reassembly
base: 020f88ca402b7d27ef165163a6e64b3f907caff3
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable
revision: 1
owned: src/reassembly.rs
base_files_sha256: cf200ed25f14ade001164df5b19a6f32b4f41c59d0edef102c166732125af9a9
cases_sha256: 70050c705b2f2e4fedad2689f5280f35d095237be1c66c81cb998eb9781a6d1a
---
tier: pro
BASE: 020f88ca402b7d27ef165163a6e64b3f907caff3
PATHS: src/reassembly.rs
NEEDS: none
TEST: sh check.sh fragment-reassembly vectors/fragment-reassembly.vec
DONE-WHEN: sh check.sh fragment-reassembly vectors/fragment-reassembly.vec
TAGS: lang=rust2 port=reliable unit=fragment-reassembly surface=port base_sha=020f88ca402b7d27ef165163a6e64b3f907caff3

# reliable port, unit fragment-reassembly, in Rust

## THE REPOSITORY

The tree at BASE is a Rust port of `reliable`, a C library (mas-bandwidth/reliable, BSD 3-Clause) that adds packet acknowledgment, fragmentation and reassembly on top of an unreliable datagram transport. The port is built one unit at a time, and this card is one unit: fragment reassembly. The units it builds on are already ported at BASE: `src/sequence.rs` (sequence), `src/sequence_buffer.rs` (sequence-buffer), `src/packet_header.rs` (packet-header), `src/fragment.rs` (fragment-header). Use them as they are; do not edit them. Edit only `src/reassembly.rs`.

- `src/reassembly.rs`: the file you write. At BASE every function in it fails.
- `src/sequence.rs`: the sequence unit, complete.
- `src/sequence_buffer.rs`: the sequence-buffer unit, complete.
- `src/packet_header.rs`: the packet-header unit, complete.
- `src/fragment.rs`: the fragment-header unit, complete.
- `src/bin/vectors/driver.rs`: the driver that turns each vector line into calls on your code. Do not edit it.
- `Cargo.toml`, `Cargo.lock`, `src/lib.rs` and `src/bin/vectors/main.rs`: the crate `reliable` (no dependencies), its module list and the vector runner. Do not edit them.
- `vectors/fragment-reassembly.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENCE-reliable`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

A reassembler collects the fragments of packets and gives back each packet once all its fragments have arrived. It is built from units supplied at BASE: the wrapping sequence comparisons, the sequence buffer (with `insert_evict`, `find`, `remove` and `advance`), the packet-header writer, and the fragment-header reader.

**create(buffer_size, max_fragments, fragment_size)**: a sequence buffer created with `buffer_size` (1 to 16384) whose values are packets under reassembly. Each such entry records `num_fragments` (the total, 1 to 256), how many fragments have arrived, which fragment ids have arrived, the packet header bytes taken from fragment 0, the payload length once the last fragment is known, and the payload data (room for `num_fragments * fragment_size` bytes).

What the fragment read guarantees when it accepts: `num_fragments <= max_fragments` (so at most 256), `fragment_id < num_fragments`, `fragment_bytes <= fragment_size`, every fragment but the last carries exactly `fragment_size` data bytes (the last may carry 0), and the data is the packet's last `fragment_bytes` bytes. So the stored fragments of a complete packet cover its payload with no gaps.

Where a language manages memory by hand, the reassembler owns each entry's payload storage and must release it whenever the buffer drops the entry: when `advance` or `insert_evict` empties or replaces its slot, on `remove`, on `reset` and when the reassembler is destroyed. The sequence buffer itself does not tell you; track the storage per slot (`sequence mod N`).

**receive(packet)** returns one of `invalid`, `duplicate`, `stored` or `complete` with the reassembled packet:

1. Read the fragment header with `max_fragments` and `fragment_size` (the fragment unit's `read`, which returns `(fragment_id, num_fragments, fragment_bytes, sequence, ack, ack_bits)` or rejects). If it rejects, the result is `invalid`.
2. Look up the entry for `sequence` with `find`. If there is none, create one with `insert_evict(sequence, entry)` for a fresh entry whose total is this fragment's `num_fragments` and which has nothing received. If `insert_evict` refuses (a stale sequence), the result is `invalid`.
3. If this fragment's `num_fragments` differs from the entry's total, the result is `invalid`.
4. If this `fragment_id` has already arrived for the entry, the result is `duplicate` and nothing changes.
5. Store the fragment. Its data is the last `fragment_bytes` bytes of the packet (the bytes after the 5-byte fragment header and, for fragment 0, after the embedded packet header). For fragment 0, the entry's header bytes are `write(sequence, ack, ack_bits)` with the values the read returned (the same bytes the fragment carried, since the read insists on the canonical form). For the last fragment (`fragment_id == num_fragments - 1`), the payload length is `(num_fragments - 1) * fragment_size + fragment_bytes`. The data goes at payload offset `fragment_id * fragment_size`. Mark the id arrived and count it.
6. If every fragment has now arrived, remove the entry (`remove(sequence)`) and the result is `complete` with the reassembled packet: the header bytes followed by the first `payload length` bytes of the payload. Otherwise the result is `stored`.

A fragment of a packet that already completed (its entry was removed in step 6) starts a new entry like any other: a one-fragment packet completes again.

**advance(s)**: the buffer's `advance(s)`; entries it empties are dropped, unfinished.

**reset()**: the buffer's `reset()`; every unfinished entry is dropped.

A complete packet is a regular packet again: header then payload, in the canonical header encoding.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`src/sequence.rs` (sequence):

```rust
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.

//! Wrapping comparison of 16-bit sequence numbers.

/// True when `s1` is newer than `s2` in wrapping order (the brief's `greater_than`).
pub fn greater_than(s1: u16, s2: u16) -> bool {
    todo!()
}

/// `greater_than(s2, s1)`.
pub fn less_than(s1: u16, s2: u16) -> bool {
    todo!()
}
```

`src/sequence_buffer.rs` (sequence-buffer):

```rust
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.

//! A ring of slots indexed by 16-bit sequence number.

#[allow(unused_imports)]
use crate::sequence::{greater_than, less_than}; // supplied at BASE

/// A ring of N slots, each empty or holding a sequence with its value of type `T`. The fields
/// are private and yours to choose: replace the placeholder.
pub struct SequenceBuffer<T> {
    placeholder: std::marker::PhantomData<T>,
}

impl<T> SequenceBuffer<T> {
    /// N is the smallest power of two at least `requested` (1 to 16384); every slot is empty and
    /// the sequence is 0.
    pub fn new(requested: usize) -> Self {
        todo!()
    }

    /// N, the slot count after rounding up.
    pub fn num_entries(&self) -> usize {
        todo!()
    }

    /// One past the newest sequence the buffer has taken in.
    pub fn sequence(&self) -> u16 {
        todo!()
    }

    /// Stores `value` for `sequence`; false (and no change) when the sequence is stale.
    pub fn insert(&mut self, sequence: u16, value: T) -> bool {
        todo!()
    }

    /// Advances first, then refuses a stale sequence; false when refused.
    pub fn insert_evict(&mut self, sequence: u16, value: T) -> bool {
        todo!()
    }

    /// Step 1 of `insert_evict` alone.
    pub fn advance(&mut self, sequence: u16) {
        todo!()
    }

    /// Empties the slot of `sequence`, whatever sequence it holds.
    pub fn remove(&mut self, sequence: u16) {
        todo!()
    }

    /// True exactly when the slot of `sequence` holds `sequence`.
    pub fn exists(&self, sequence: u16) -> bool {
        todo!()
    }

    /// The stored value when `exists(sequence)`, otherwise `None`.
    pub fn find(&self, sequence: u16) -> Option<&T> {
        todo!()
    }

    /// `find`, for changing the stored value in place.
    pub fn find_mut(&mut self, sequence: u16) -> Option<&mut T> {
        todo!()
    }

    /// False exactly when the sequence is stale.
    pub fn test_insert(&self, sequence: u16) -> bool {
        todo!()
    }

    /// `(ack, ack_bits)`: ack is `sequence - 1` (mod 65536); bit i of ack_bits is set when
    /// `exists(ack - i)`.
    pub fn generate_ack_bits(&self) -> (u16, u32) {
        todo!()
    }

    /// Empties every slot and sets the sequence to 0; N does not change.
    pub fn reset(&mut self) {
        todo!()
    }
}
```

`src/packet_header.rs` (packet-header):

```rust
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.

//! The regular packet header: prefix byte, sequence, ack and ack_bits.

/// The longest packet header.
pub const MAX_PACKET_HEADER_BYTES: usize = 9;

/// The content of a regular packet header.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PacketHeader {
    pub sequence: u16,
    pub ack: u16,
    pub ack_bits: u32,
}

/// The header bytes (4 to 9 of them).
pub fn write_packet_header(sequence: u16, ack: u16, ack_bits: u32) -> Vec<u8> {
    todo!()
}

/// `Some((header, consumed))`, where `consumed` is the number of header bytes, or `None` to reject.
pub fn read_packet_header(data: &[u8]) -> Option<(PacketHeader, usize)> {
    todo!()
}
```

`src/fragment.rs` (fragment-header):

```rust
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.

//! Fragment headers: splitting a packet into fragments and reading one back.

#[allow(unused_imports)]
use crate::packet_header::{read_packet_header, write_packet_header}; // supplied at BASE

/// The length of a fragment header.
pub const FRAGMENT_HEADER_BYTES: usize = 5;

/// What `read_fragment_header` returns: the brief's (fragment_id, num_fragments, fragment_bytes,
/// sequence, ack, ack_bits).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct FragmentHeader {
    pub fragment_id: usize,
    pub num_fragments: usize,
    pub fragment_bytes: usize,
    pub sequence: u16,
    pub ack: u16,
    pub ack_bits: u32,
}

/// Every fragment of the packet, in order.
pub fn split_packet(sequence: u16, ack: u16, ack_bits: u32, payload: &[u8], fragment_size: usize) -> Vec<Vec<u8>> {
    todo!()
}

/// The fragment header, or `None` to reject.
pub fn read_fragment_header(data: &[u8], max_fragments: usize, fragment_size: usize) -> Option<FragmentHeader> {
    todo!()
}
```

## THE INTERFACE

This is `src/reassembly.rs` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```rust
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.

//! Reassembly of fragmented packets.

#[allow(unused_imports)]
use crate::fragment::{read_fragment_header, FRAGMENT_HEADER_BYTES}; // supplied at BASE
#[allow(unused_imports)]
use crate::packet_header::write_packet_header; // supplied at BASE
#[allow(unused_imports)]
use crate::sequence_buffer::SequenceBuffer; // supplied at BASE

/// The outcome of `FragmentReassembler::receive`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Reassembly {
    Invalid,
    Duplicate,
    Stored,
    /// The reassembled packet: header then payload.
    Complete(Vec<u8>),
}

/// Collects fragments and gives back each packet once all have arrived. The fields are private
/// and yours to choose: replace the placeholder.
pub struct FragmentReassembler {
    placeholder: (),
}

impl FragmentReassembler {
    /// The brief's create(buffer_size, max_fragments, fragment_size).
    pub fn new(buffer_size: usize, max_fragments: usize, fragment_size: usize) -> Self {
        todo!()
    }

    /// `Reassembly::Complete(packet)` with the reassembled packet (header then payload), or
    /// `Reassembly::Invalid`, `Reassembly::Duplicate` or `Reassembly::Stored`.
    pub fn receive(&mut self, packet: &[u8]) -> Reassembly {
        todo!()
    }

    /// The buffer's `advance`; entries it empties are dropped, unfinished.
    pub fn advance(&mut self, sequence: u16) {
        todo!()
    }

    /// Drops every unfinished entry.
    pub fn reset(&mut self) {
        todo!()
    }
}
```

- The library crate is `reliable`; `src/lib.rs` declares one `pub mod` per unit present in the tree, and modules use each other as `use crate::<module>::...;` (for example `use crate::sequence::greater_than;`). The driver uses them as `reliable::<module>::...`.
- `check.sh` runs `cargo build --offline --quiet --bin vectors` (with `CARGO_BUILD_JOBS=2`) and then `target/debug/vectors <unit> <vector file>` from the root of the tree. The build is a debug build, so integer overflow panics: use `wrapping_add`/`wrapping_sub` for sequence arithmetic on `u16`. A panic in a call fails that vector line only.
- Sequence numbers are `u16` and `ack_bits` is `u32`. Warnings do not fail the build; errors do.

## PUBLIC VECTORS

`vectors/fragment-reassembly.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token. Byte strings are lowercase hex; `-` is an empty byte string. A `new` request makes a fresh object, and every later request acts on it until the next `new`.

| request | calls | reply |
|---|---|---|
| `new BUFSIZE MAXF FSIZE` | create a reassembler; it replaces the previous one | `ok` |
| `receive HEX` | `receive(packet)` on the bytes `HEX` | `invalid`, `duplicate`, `stored`, or `complete HEX` with the reassembled packet |
| `advance S` | `advance(S)` | `ok` |
| `reset` | `reset()` | `ok` |

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Rust 1.85 or newer (edition 2021) with cargo, standard library only, no crates. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
