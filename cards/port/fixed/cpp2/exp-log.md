---
language: cpp2
library: fixed
unit: exp-log
slot: port-fixed-exp-log
base: 3e6edb1a496aab2edb2904a8c8aa3e5172acccab
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/fixed
revision: 1
owned: fixed/exp_log.hpp
base_files_sha256: a959d4e205023ef46e631fe39cbd78c491e4ce6feceb5e5d73fee664d6c41858
cases_sha256: 229fcc78c842bef15df9f804e78ec071977c02480b750c29e5665e01ef2a208b
---
tier: pro
BASE: 3e6edb1a496aab2edb2904a8c8aa3e5172acccab
PATHS: fixed/exp_log.hpp
NEEDS: none
TEST: sh check.sh exp-log vectors/exp-log.vec
DONE-WHEN: sh check.sh exp-log vectors/exp-log.vec
TAGS: lang=cpp2 port=fixed unit=exp-log surface=port base_sha=3e6edb1a496aab2edb2904a8c8aa3e5172acccab

# fixed port, unit exp-log, in C++

## THE REPOSITORY

The tree at BASE is a C++ port of `fixed`, a deterministic fixed-point maths library in C (mas-bandwidth/fixed, MIT, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude; derived from Box3D by Erin Catto) whose Q48.16 arithmetic is pure integer and bit-identical on every platform. The port is built one unit at a time, and this card is one unit: log2, exp2, pow and lerp. The units it builds on are already ported at BASE: `fixed/scalar.hpp` (scalar). Use them as they are; do not edit them. Edit only `fixed/exp_log.hpp`.

- `fixed/exp_log.hpp`: the file you write. At BASE every function in it fails.
- `fixed/scalar.hpp`: the scalar unit, complete.
- `tests/driver_exp_log.cpp`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/run.cpp` and `tests/runner.hpp`: the vector runner. Do not edit them.
- `vectors/exp-log.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENSE-fixed`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

The base-2 logarithm and exponential, `pow` and `lerp` on Q48.16 `fixed` values (raw signed 64-bit integers; `r` stands for `r / 65536`), in pure integer arithmetic. Results must be bit-identical to the procedures below. Each function takes and returns raw signed 64-bit integers. The scalar unit (`mul`, `ONE`) is supplied at BASE. `>>` is an arithmetic shift; unsigned values are 64-bit unless said otherwise.

**log2(a)**:

1. If `a <= 0`, return `-2^63` (the most negative 64-bit integer).
2. `msb` = index of the highest set bit of `a` (0 to 62, since `a` is a positive signed 64-bit value). `integer = msb - 16`.
3. Mantissa `m` (unsigned 64-bit, Q2.62): `a << (62 - msb)`, a value in `[2^62, 2^63)`.
4. `fraction = 0`. Repeat 32 times: `sq = m * m` (exact 128-bit); `fraction = fraction * 2`; if `sq >= 2^125`, add 1 to `fraction` and set `m = (sq >> 63)` (low 64 bits); otherwise `m = (sq >> 62)` (low 64 bits).
5. Return `integer * 65536 + ((fraction + 32768) >> 16)` (`fraction` is unsigned, below `2^32`).

**exp2(a)**:

1. `n = a >> 16`. If `n >= 47`, return `2^63 - 1`. If `n < -17`, return `0`.
2. `f = a - n * 65536` (in `[0, 65536)`), `r = 2^32` (unsigned).
3. For `k` from 0 to 15: if bit `15 - k` of `f` is set, `r = (r * T[k]) >> 32` (exact 128-bit product, low 64 bits kept), with `T` = `0x16A09E668, 0x1306FE0A3, 0x1172B83C8, 0x10B5586D0, 0x1059B0D31, 0x102C9A3E7, 0x10163DAA0, 0x100B1AFA6, 0x10058C86E, 0x1002C605E, 0x100162F39, 0x1000B175F, 0x100058BA0, 0x10002C5CC, 0x1000162E5, 0x10000B172` (`T[k]` is `2^(2^-(k+1))` in Q32.32).
4. `shift = 16 - n` (from -30 to 33, given step 1). If `shift <= 0`, return `r << -shift` (it fits a signed 64-bit value: `r < 2^33`). Otherwise return `(r + 2^(shift - 1)) >> shift`.

**pow(base, exponent)**: `0` if `base <= 0`; `ONE` if `exponent == 0`; otherwise `exp2(mul(exponent, log2(base)))`.

**lerp(a, b, t)**: `mul(ONE - t, a) + mul(t, b)`. `ONE - t` and the final sum are plain 64-bit operations; the vectors keep them inside the signed 64-bit range, so neither wraps.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`fixed/scalar.hpp` (scalar):

```cpp
// Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
// Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
// Q48.16 scalar arithmetic: a fixed value is an int64_t raw r standing for r / 65536. Every function
// returns its result as a raw value.
#pragma once

#include <cstdint>
#include <stdexcept>

namespace fx {

inline constexpr int64_t ONE = 65536;
inline constexpr int64_t HALF = 32768;
inline constexpr int64_t MAX = INT64_MAX;
inline constexpr int64_t MIN = -INT64_MAX;  // not INT64_MIN

// The standard's mul: rounded product, wrapped to 64 bits.
inline int64_t mul(int64_t a, int64_t b) {
    throw std::logic_error("not implemented: mul");
}

// The standard's div: truncated quotient, saturated to [MIN, MAX].
inline int64_t div(int64_t a, int64_t b) {
    throw std::logic_error("not implemented: div");
}

// The standard's muldiv: a * b / c with one truncation, saturated.
inline int64_t muldiv(int64_t a, int64_t b, int64_t c) {
    throw std::logic_error("not implemented: muldiv");
}

// The standard's add_sat.
inline int64_t add_sat(int64_t a, int64_t b) {
    throw std::logic_error("not implemented: add_sat");
}

// The standard's sub_sat.
inline int64_t sub_sat(int64_t a, int64_t b) {
    throw std::logic_error("not implemented: sub_sat");
}

inline int64_t abs(int64_t a) {
    throw std::logic_error("not implemented: abs");
}

inline int64_t min(int64_t a, int64_t b) {
    throw std::logic_error("not implemented: min");
}

inline int64_t max(int64_t a, int64_t b) {
    throw std::logic_error("not implemented: max");
}

// lower <= upper.
inline int64_t clamp(int64_t a, int64_t lower, int64_t upper) {
    throw std::logic_error("not implemented: clamp");
}

// i * 65536, wrapped.
inline int64_t from_int(int64_t i) {
    throw std::logic_error("not implemented: from_int");
}

// The integer part, truncated toward zero.
inline int32_t trunc_to_int(int64_t a) {
    throw std::logic_error("not implemented: trunc_to_int");
}

// The integer part, toward negative infinity.
inline int32_t floor_to_int(int64_t a) {
    throw std::logic_error("not implemented: floor_to_int");
}

// Rounded to nearest, ties toward positive infinity.
inline int32_t round_to_int(int64_t a) {
    throw std::logic_error("not implemented: round_to_int");
}

// a with its low 16 bits cleared.
inline int64_t floor(int64_t a) {
    throw std::logic_error("not implemented: floor");
}

// The standard's ceil (the add wraps at the top of the range).
inline int64_t ceil(int64_t a) {
    throw std::logic_error("not implemented: ceil");
}

}  // namespace fx
```

## THE INTERFACE

This is `fixed/exp_log.hpp` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```cpp
// Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
// Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
// log2, exp2, pow and lerp. Every argument and result is a Q48.16 raw value.
#pragma once

#include <cstdint>
#include <stdexcept>

#include "fixed/scalar.hpp"  // supplied at BASE: mul, ONE

namespace fx {

// The standard's log2; INT64_MIN for a <= 0.
inline int64_t log2(int64_t a) {
    throw std::logic_error("not implemented: log2");
}

// The standard's exp2; INT64_MAX when the integer part is 47 or more, 0 below -17.
inline int64_t exp2(int64_t a) {
    throw std::logic_error("not implemented: exp2");
}

// The standard's pow.
inline int64_t pow(int64_t base, int64_t exponent) {
    throw std::logic_error("not implemented: pow");
}

// The standard's lerp.
inline int64_t lerp(int64_t a, int64_t b, int64_t t) {
    throw std::logic_error("not implemented: lerp");
}

}  // namespace fx
```

- Every unit is a header-only module in namespace `fx` under `fixed/`; headers include each other as `#include "fixed/<unit>.hpp"` (the include path is the tree root). Define functions `inline`; put private helpers in a nested namespace named after the unit (for example `fx::trig_detail`), because several units' headers land in one translation unit and two helpers of the same name in `fx` would collide.
- Raw values are `int64_t` (Q48.16, Q32.32), `int32_t` (Q2.30 and the `*_to_int` results) and `uint64_t`. For 128-bit intermediates use GCC's `__int128` and `unsigned __int128` (declare them as `__extension__ typedef __int128 i128;`). In C++20 `>>` of a negative value is an arithmetic shift (floor), `/` truncates toward zero, and converting an out-of-range integer to `int64_t` reduces it modulo 2^64.
- The unit's functions share names with `<cmath>` (`sqrt`, `log2`, `exp2`, `pow`, `floor`, `ceil`, `abs`): inside namespace `fx` an unqualified call finds the `fx` one.
- `check.sh` compiles `tests/run.cpp` and the unit's driver (which includes the unit's header) with `c++ -std=c++20 -O1 -Wall -Werror -I.` into a temporary directory and runs the result over the vector file. A warning is a build failure.
- At BASE every function throws `std::logic_error`; the runner counts a line whose driver call throws any exception as failed and goes on.
- The build compiler is GCC: `-Wall` includes `-Wmisleading-indentation`, so two statements on one line after an unbraced `if` or `for` fail the build.

## PUBLIC VECTORS

`vectors/exp-log.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

Every argument and reply is a decimal raw integer: `log2 A`, `exp2 A`, `pow BASE EXPONENT` and `lerp A B T` each reply with the function's result.

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: C++20 built with `c++ -std=c++20 -O1 -Wall -Werror` (GCC), the C++ standard library only; GCC's `__int128` is allowed. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
