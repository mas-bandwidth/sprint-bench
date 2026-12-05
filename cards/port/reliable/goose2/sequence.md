---
language: goose2
library: reliable
unit: sequence
slot: port-reliable-sequence
base: dbd1b8682bcbcd4fcf2128ee73814cbba1c1dd82
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable
revision: 1
owned: reliable/sequence.goose
base_files_sha256: 8d148d7c0b213831281cc4bc2e1682af32ad14869ba627ec9208cd6439475a36
cases_sha256: 691fd283942068ae23f69cc7d09d0595e3a2ce79205e95fdf7901546299f23da
---
tier: pro
BASE: dbd1b8682bcbcd4fcf2128ee73814cbba1c1dd82
PATHS: reliable/sequence.goose
NEEDS: none
TEST: sh check.sh sequence vectors/sequence.vec
DONE-WHEN: sh check.sh sequence vectors/sequence.vec
TAGS: lang=goose2 port=reliable unit=sequence surface=port base_sha=dbd1b8682bcbcd4fcf2128ee73814cbba1c1dd82

# reliable port, unit sequence, in Goose

The language is Goose (v2026.2), a compiled language with data stacks instead of a heap; `goose2` in this card's labels is the benchmark's name for its Goose slot.

## THE REPOSITORY

The tree at BASE is a Goose port of `reliable`, a C library (mas-bandwidth/reliable, BSD 3-Clause) that adds packet acknowledgment, fragmentation and reassembly on top of an unreliable datagram transport. The port is built one unit at a time, and this card is one unit: wrapping sequence comparison. It builds on no other unit. Edit only `reliable/sequence.goose`.

- `reliable/sequence.goose`: the file you write. At BASE every function in it fails.
- `driver_sequence.goose`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/runner.goose`: the vector runner the driver imports. Do not edit it.
- `vectors/sequence.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENCE-reliable`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

Sequence numbers are unsigned 16-bit integers, 0 to 65535, that wrap: the number after 65535 is 0. Two operations compare them in wrapping order.

- `greater_than(s1, s2)` is true exactly when either
  - `s1 > s2` and `s1 - s2 <= 32768`, or
  - `s1 < s2` and `s2 - s1 > 32768`,

  where `>`, `<` and `-` act on the plain non-negative values. Otherwise it is false; in particular it is false when `s1 == s2`.
- `less_than(s1, s2)` is `greater_than(s2, s1)`.

The rule is not symmetric at a distance of exactly 32768: `greater_than(32768, 0)` is true and `greater_than(0, 32768)` is false, so `less_than(0, 32768)` is true and `less_than(32768, 0)` is false. Arguments are always in 0 to 65535.

## THE INTERFACE

This is `reliable/sequence.goose` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```goose
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.
//
// Wrapping comparison of 16-bit sequence numbers.
namespace reliable;

// True when s1 is newer than s2 in wrapping order (the standard's greater_than).
fn greater_than(s1: u16, s2: u16) -> bool {
    // Not implemented: a placeholder result, wrong for the vectors.
    return false;
}

// greater_than(s2, s1).
fn less_than(s1: u16, s2: u16) -> bool {
    // Not implemented: a placeholder result, wrong for the vectors.
    return false;
}
```

- Every module under `reliable/` starts with `namespace reliable;` and imports the modules it uses relative to itself (`import .sequence;`, `import .packet_header;`); the driver, a root file at the top of the tree, imports `reliable.<module>` and calls `reliable::name(...)`.
- `check.sh` runs `goose run driver_sequence.goose -- sequence <vector file>` from the root of the tree (the program's arguments follow `--`). The compiler prints `parsed ok` / `typechecked ok` / `bce:` lines and warnings on stderr; a compile error ends the run before any vector is checked. Under `goose run` a signed `i64` overflow wraps (two's complement) rather than trapping, but the language reference lets debug builds abort on it, so do wrapping arithmetic on `u64`.
- At BASE every function of your file returns a placeholder (`0`, `false`, `null`, an empty result) or does nothing, so the run ends `FAIL <unit>: k of N lines`. A runtime error (an `abort`, an out-of-bounds index, a push past a limited array's capacity) ends the whole run with `goose runtime error: ...` and no PASS line; the runner cannot catch it per line.
- Inside `namespace reliable` a function name the namespace declares (`find`, `reset`, `advance`, `receive`, ...) hides the standard library's overloads of that name: call the library's as `::find(xs, sub)`. Names the namespace does not declare (`min`, `max`, `abs`, `copy_into`, `sqrt` after `import math;`) resolve as usual.
- Arithmetic happens at the operands' own width: `u8 + 1` is an 8-bit add (255 + 1 is 0), so widen first (`(data[4] as i64) + 1`). `u16` arithmetic wraps mod 65536, which is the sequence arithmetic (`sequence + 1`, `ack - i`); a `u16` or `u32` meeting an `i64` widens to `i64` (`b.sequence - b.num_entries` can be negative), `x as! u16` wraps an `i64` back into range and `x as u16` checks the range. `%` is Euclidean (never negative).
- Several results are returned as `return a, b, true;` and bound as `let a, b, ok = f(...);`; a reject returns placeholder values with `false`.
- A struct holds at most one grow-only `T[>..]`, as its last field, and a struct with variable-size fields before it cannot hand out references to it. Storage sized at creation is a limited array `T[..]` (fixed-size elements): build it with `[..capacity]` in the struct literal, then `.resize(n, fill)` or `.push(v)` up to the capacity; such a struct is variable-size, can be a field of another struct, and its elements stay writable (`b.slots[i] = v`).
- A `SequenceBuffer<T>` stores its values in limited arrays, so `T` must be fixed-size (scalars, fixed arrays such as `bool[256]`, limited arrays such as `u8[..9]`, structs of those). A value whose size is chosen at run time, such as a reassembled packet's payload, cannot be a `T`: keep it in a store of its own (for example a `u8[..]` field sized at creation, indexed by the slot) and put only fixed-size bookkeeping in the buffer. A `SequenceBuffer` (or any struct holding one) goes into another struct by building it inside the struct literal: `FragmentReassembler { ..., buffer: create_sequence_buffer<Entry>(buffer_size), ... }`.
- `T?` is a nullable reference: `return b.values[i];` from a `-> T?` function returns a reference into the storage, `return null;` none; narrow it with `if v { ... }` or `guard v else { ... }`, and writes through it (`v.acked = true`) change the stored value.
- Non-fixed values (`u8[>..]` and other arrays) are never copied implicitly: pass a view (`packet[..]`) to a block or a `const u8[:]` parameter, or `copy(x)` for a copy. A block's parameters arrive by value and its value is its last expression. For the endpoint unit only: function values cannot be stored, so its transport and application are blocks passed to each `send`/`receive` call and called there as `TRANSMIT(packet)` / `PROCESS(sequence, payload)`.
- A recursive call needs `recursive fn` and may not hold growable data across the call; a reassembled packet can instead go through a helper that both the regular and the fragment path of `receive` call.

## PUBLIC VECTORS

`vectors/sequence.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

| request | calls | reply |
|---|---|---|
| `greater S1 S2` | `greater_than(S1, S2)` | `true` or `false` |
| `less S1 S2` | `less_than(S1, S2)` | `true` or `false` |

Both functions return the language's boolean type (in Python `True` or `False`, never `0` or `1`).

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Goose v2026.2 (`goose run`), its standard library only. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
