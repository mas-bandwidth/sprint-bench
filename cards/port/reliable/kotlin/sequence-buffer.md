---
language: kotlin
library: reliable
unit: sequence-buffer
slot: port-reliable-sequence-buffer
base: acf00c8013b5823ae0f6fb641aea7aca2ee571fd
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable
revision: 1
owned: src/reliable/SequenceBuffer.kt
base_files_sha256: ee4c6cf9c573ff9c44e778664d628e5db7c9d34fec1bb5f4d2510a90dd113ba8
cases_sha256: 12151e974473f405a1eb3989cc1b5d6cfa5a79de42a4d93898a853a00ae84cff
---
tier: pro
BASE: acf00c8013b5823ae0f6fb641aea7aca2ee571fd
PATHS: src/reliable/SequenceBuffer.kt
NEEDS: none
TEST: sh check.sh sequence-buffer vectors/sequence-buffer.vec
DONE-WHEN: sh check.sh sequence-buffer vectors/sequence-buffer.vec
TAGS: lang=kotlin port=reliable unit=sequence-buffer surface=port base_sha=acf00c8013b5823ae0f6fb641aea7aca2ee571fd

# reliable port, unit sequence-buffer, in Kotlin

## THE REPOSITORY

The tree at BASE is a Kotlin port of `reliable`, a C library (mas-bandwidth/reliable, BSD 3-Clause) that adds packet acknowledgment, fragmentation and reassembly on top of an unreliable datagram transport. The port is built one unit at a time, and this card is one unit: the sequence buffer. The units it builds on are already ported at BASE: `src/reliable/Sequence.kt` (sequence). Use them as they are; do not edit them. Edit only `src/reliable/SequenceBuffer.kt`.

- `src/reliable/SequenceBuffer.kt`: the file you write. At BASE every function in it fails.
- `src/reliable/Sequence.kt`: the sequence unit, complete.
- `tests/reliable/Driver.kt`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/reliable/Run.kt`: the vector runner. Do not edit it.
- `vectors/sequence-buffer.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENCE-reliable`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

A sequence buffer is a ring of `N` slots. Slot `s mod N` holds the entry for sequence `s`: either empty, or a stored sequence number together with one value. The buffer also keeps `sequence`, one past the newest sequence it has taken in (it starts at 0). All sequence arithmetic is modulo 65536, and `greater_than`/`less_than` are the wrapping comparisons of the sequence unit (supplied at BASE).

- **create(requested)**: `requested` is 1 to 16384. `N` is the smallest power of two that is at least `requested` (1 gives 1, 3 gives 4, 100 gives 128, 1000 gives 1024, 16384 gives 16384). Every slot is empty and `sequence` is 0.
- **remove_range(start, finish)** (internal): if `finish < start`, add 65536 to `finish`. If `finish - start < N`, empty the slot of every integer `k` from `start` to `finish` inclusive (the slot of `k` is `k mod N`). Otherwise empty every slot.
- **insert(s, value)**:
  1. If `less_than(s, (sequence - N) mod 65536)`, refuse: the sequence is stale and nothing changes.
  2. If `greater_than((s + 1) mod 65536, sequence)`, call `remove_range(sequence, s)` and set `sequence` to `(s + 1) mod 65536`.
  3. Store `s` and `value` in slot `s mod N`, replacing whatever was there, and accept.
- **insert_evict(s, value)** checks in the other order:
  1. If `greater_than((s + 1) mod 65536, sequence)`, call `remove_range(sequence, s)` and set `sequence` to `(s + 1) mod 65536`.
  2. Otherwise, if `less_than(s, (sequence - N) mod 65536)`, refuse and change nothing.
  3. Store `s` and `value` in slot `s mod N` and accept.

  The two differ only for a sequence that is both ahead of the window and stale by step 1 of `insert` (for example `N = 16384`, `sequence = 0`, `s = 20000`): `insert` refuses it and `insert_evict` takes it.
- **advance(s)**: step 1 of `insert_evict` alone.
- **remove(s)**: empty slot `s mod N`, whatever sequence it holds.
- **exists(s)**: true exactly when slot `s mod N` holds sequence `s`.
- **find(s)**: the stored value when `exists(s)`, otherwise none.
- **test_insert(s)**: false when `less_than(s, (sequence - N) mod 65536)`, otherwise true.
- **generate_ack_bits()**: `ack = (sequence - 1) mod 65536`; `ack_bits` is a 32-bit unsigned value whose bit `i` (for `i` from 0 to 31) is set exactly when `exists((ack - i) mod 65536)`. A fresh buffer gives `ack = 65535`, `ack_bits = 0`.
- **reset()**: empty every slot and set `sequence` to 0. `N` does not change.
- **sequence** and **N** are readable fields of the buffer; the interface names them (in Python, `num_entries` for `N` and `sequence`).

Operations described as true or false return the language's boolean type (in Python, `True` or `False`, never `0` or `1`); `insert` and `insert_evict` return true when they accept and false when they refuse.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`src/reliable/Sequence.kt` (sequence):

```kotlin
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.
// Wrapping comparison of 16-bit sequence numbers.
package reliable

/** True when s1 is newer than s2 in wrapping order (the standard's greater_than); both are in 0 to 65535. */
fun greaterThan(s1: Int, s2: Int): Boolean = TODO("not implemented")

/** greaterThan(s2, s1). */
fun lessThan(s1: Int, s2: Int): Boolean = TODO("not implemented")
```

## THE INTERFACE

This is `src/reliable/SequenceBuffer.kt` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```kotlin
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.
// A ring of slots indexed by 16-bit sequence number.
// greaterThan and lessThan (the sequence unit, src/reliable/Sequence.kt) are supplied at BASE.
package reliable

/** The result of generateAckBits: ack in 0 to 65535 and the 32 ack bits. */
data class AckBits(val ack: Int, val ackBits: UInt)

/**
 * A buffer of N slots holding values of type T, N the smallest power of two at least requested
 * (1 to 16384). Sequence numbers are Ints in 0 to 65535.
 */
class SequenceBuffer<T : Any>(requested: Int) {
    /** N, after rounding up (the vectors' "new" reply). */
    val numEntries: Int
        get() = TODO("not implemented")

    /** One past the newest sequence taken in, 0 to 65535 (the vectors' "next" reply). */
    val sequence: Int
        get() = TODO("not implemented")

    /** Store value for sequence; false (and no change) when stale. */
    fun insert(sequence: Int, value: T): Boolean = TODO("not implemented")

    /** Advance first, then refuse a stale sequence; false when refused. */
    fun insertEvict(sequence: Int, value: T): Boolean = TODO("not implemented")

    fun advance(sequence: Int): Unit = TODO("not implemented")

    fun remove(sequence: Int): Unit = TODO("not implemented")

    fun exists(sequence: Int): Boolean = TODO("not implemented")

    /** The stored value, or null. */
    fun find(sequence: Int): T? = TODO("not implemented")

    fun testInsert(sequence: Int): Boolean = TODO("not implemented")

    fun generateAckBits(): AckBits = TODO("not implemented")

    fun reset(): Unit = TODO("not implemented")
}
```

- Every source file is in package `reliable` (`package reliable`), under `src/reliable/` with the tests under `tests/reliable/`; top-level functions, constants and classes of the package are used by simple name with no import.
- `check.sh` compiles every `.kt` file under `src/` and `tests/` with one `kotlinc` call into a jar in a temporary directory (this takes several seconds), then runs `reliable.RunKt` with `java`; a compile error fails the gate.
- Top-level names share one package namespace across all files, classes included: a top-level `private` function or constant is visible only in its own file, but two top-level classes of the same name in different files clash even when both are `private`. Make helpers you add `private` and give any helper class a distinctive name (or nest it inside your class or object).
- Sequence numbers are `Int` values in 0 to 65535: mask with `and 0xFFFF` after arithmetic. `ackBits` is a `UInt`: `UInt` literals take a `u` suffix (`0xFFFFFFFFu`), shifts are `shl`/`shr` (logical for `UInt`), and converting between `Int`, `UInt` and `Byte` needs explicit `.toInt()`, `.toUInt()`, `.toByte()`.
- `and`, `or`, `xor`, `shl` and `shr` are infix functions that bind looser than `==` and `!=`: write `(x and 1) != 0`, not `x and 1 != 0`.
- `Byte` is signed: read a byte as `b[i].toInt() and 0xFF`.
- `TODO("not implemented")` throws `NotImplementedError`; replace every one of them in your file.

## PUBLIC VECTORS

`vectors/sequence-buffer.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token. A `new` request makes a fresh object, and every later request acts on it until the next `new`.

| request | calls | reply |
|---|---|---|
| `new N` | create a buffer with `requested = N`; it replaces the previous one | the buffer's `N` after rounding, decimal |
| `insert S V` | `insert(S, V)` with the integer value `V` | `ok` if accepted, `stale` if refused |
| `insert_evict S V` | `insert_evict(S, V)` | `ok` or `stale` |
| `exists S` | `exists(S)` | `true` or `false` |
| `find S` | `find(S)` | the stored value, decimal, or `none` |
| `remove S` | `remove(S)` | `ok` |
| `advance S` | `advance(S)` | `ok` |
| `test_insert S` | `test_insert(S)` | `true` or `false` |
| `ack_bits` | `generate_ack_bits()` | `ACK ACK_BITS`, both decimal, `ACK_BITS` unsigned |
| `next` | read the buffer's `sequence` | decimal |
| `reset` | `reset()` | `ok` |

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Kotlin 2.x for the JVM (kotlinc) on Java 21, the Kotlin standard library only, no Gradle or Maven. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
