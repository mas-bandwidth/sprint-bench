---
language: java2
library: reliable
unit: rtt-stats
slot: port-reliable-rtt-stats
base: 41407c3bd7f6d9cf0934221a94f12ec6a2789fa6
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable
revision: 1
owned: src/reliable/RttStats.java
base_files_sha256: 2f45668507ba6a5c097a25466ef71187691f8851ecdd6de8d1169bf196266d1b
cases_sha256: e2e9468b03a98b6914b735c07f8363c677d54d749ddae2d63201e21dc3964b6c
---
tier: pro
BASE: 41407c3bd7f6d9cf0934221a94f12ec6a2789fa6
PATHS: src/reliable/RttStats.java
NEEDS: none
TEST: sh check.sh rtt-stats vectors/rtt-stats.vec
DONE-WHEN: sh check.sh rtt-stats vectors/rtt-stats.vec
TAGS: lang=java2 port=reliable unit=rtt-stats surface=port base_sha=41407c3bd7f6d9cf0934221a94f12ec6a2789fa6

# reliable port, unit rtt-stats, in Java

## THE REPOSITORY

The tree at BASE is a Java port of `reliable`, a C library (mas-bandwidth/reliable, BSD 3-Clause) that adds packet acknowledgment, fragmentation and reassembly on top of an unreliable datagram transport. The port is built one unit at a time, and this card is one unit: RTT statistics and smoothing. It builds on no other unit. Edit only `src/reliable/RttStats.java`.

- `src/reliable/RttStats.java`: the file you write. At BASE every function in it fails.
- `tests/reliable/Driver.java`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/reliable/Run.java`: the vector runner. Do not edit it.
- `vectors/rtt-stats.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENCE-reliable`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

Round-trip time (RTT) statistics, in milliseconds, over a history of samples, and the two exponential smoothing rules the endpoint uses.

**stats(history)** takes a list of numbers; an entry below 0 is an empty slot and every entry at or above 0 (0 included) is a sample. It returns six numbers:

1. `rtt_min`, `rtt_max`, `rtt_avg`: the smallest sample, the largest sample, and the sum of the samples divided by their count.
2. `jitter_avg_vs_min`: the mean of `sample - rtt_min` over the samples.
3. `jitter_max_vs_min`: the largest `sample - rtt_min` over the samples.
4. `jitter_stddev_vs_avg`: the square root of the mean of `(sample - rtt_avg)^2` over the samples.

With no samples at all, all six are 0.

**smooth_rtt(current, sample, factor)**: if `current == 0` and `sample > 0`, or `|current - sample| < 0.00001`, the result is `sample`; otherwise it is `current + (sample - current) * factor`.

**smooth(current, sample, factor)**: if `|current - sample| > 0.00001`, the result is `current + (sample - current) * factor`; otherwise it is `sample`.

The reference computes in 32-bit floating point; the vectors accept any result within `0.001 * max(1, |expected|)` of the reference, so 64-bit arithmetic is fine.

## THE INTERFACE

This is `src/reliable/RttStats.java` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```java
// Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
// BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.
// RTT statistics and the smoothing rules.
package reliable;

/** The six RTT statistics, in milliseconds. */
public record RttStats(double rttMin, double rttMax, double rttAvg,
                       double jitterAvgVsMin, double jitterMaxVsMin, double jitterStddevVsAvg) {

    /** The standard's stats: the statistics over a history; an entry below 0 is an empty slot. */
    public static RttStats of(double[] history) {
        throw new UnsupportedOperationException("not implemented");
    }

    public static double smoothRtt(double current, double sample, double factor) {
        throw new UnsupportedOperationException("not implemented");
    }

    public static double smooth(double current, double sample, double factor) {
        throw new UnsupportedOperationException("not implemented");
    }
}
```

- Every source file is in package `reliable` (`package reliable;`), under `src/reliable/` with the tests under `tests/reliable/`; classes in the package use each other by simple name with no import.
- `check.sh` compiles every `.java` file under `src/` and `tests/` with one `javac --release 21` call into a temporary directory, then runs `java reliable.Run <unit> <vector file>`; a compile error fails the gate.
- Java has no unsigned integers. Sequence numbers are `int` values in 0 to 65535: mask with `& 0xFFFF` after arithmetic. `ackBits` is a `long` holding 0 to 4294967295 (0xFFFFFFFFL): mask with `& 0xFFFFFFFFL`, and write long literals with an `L` suffix (`1L << 31`).
- `byte` is signed: read a byte as `b[i] & 0xFF`, and store with a `(byte)` cast.
- Integer arithmetic on `int` wraps silently on overflow; widen to `long` before a product or sum that can exceed 2147483647.

## PUBLIC VECTORS

`vectors/rtt-stats.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token. Reply numbers are compared with a tolerance: any value within `0.001 * max(1, |expected|)` of the expected number matches (the expected tokens are written with a leading `~`).

| request | calls | reply |
|---|---|---|
| `stats V1 V2 ...` | `stats` on the list of numbers `V1, V2, ...` (at least one) | `RTT_MIN RTT_MAX RTT_AVG JITTER_AVG_VS_MIN JITTER_MAX_VS_MIN JITTER_STDDEV_VS_AVG` |
| `smooth_rtt C S F` | `smooth_rtt(C, S, F)` | one number |
| `smooth C S F` | `smooth(C, S, F)` | one number |

The inputs are decimal numbers (`-1`, `0`, `33.25`, `0.00249999994`); every reply number is compared within the tolerance.

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Java 21 (OpenJDK javac and java), standard library only, no Gradle or Maven. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
