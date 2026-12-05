---
language: zig
library: fixed
unit: atan2
slot: port-fixed-atan2
base: 49fd5ea588f800960908e770c6ef15f9f90a8b02
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/fixed
revision: 2
owned: src/atan2.zig
base_files_sha256: d28302742c8cf629f2c5ed8726500d9fcb8f8c87e21eef40b3b1a01239002e6e
cases_sha256: cc86c7d874167e7f3907a2d7254bdc058f72f63f992df226508f3df18936eb6b
---
tier: pro
BASE: 49fd5ea588f800960908e770c6ef15f9f90a8b02
PATHS: src/atan2.zig
NEEDS: none
TEST: sh check.sh atan2 vectors/atan2.vec
DONE-WHEN: sh check.sh atan2 vectors/atan2.vec
TAGS: lang=zig port=fixed unit=atan2 surface=port base_sha=49fd5ea588f800960908e770c6ef15f9f90a8b02

# fixed port, unit atan2, in Zig

## THE REPOSITORY

The tree at BASE is a Zig port of `fixed`, a deterministic fixed-point maths library in C (mas-bandwidth/fixed, MIT, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude; derived from Box3D by Erin Catto) whose Q48.16 arithmetic is pure integer and bit-identical on every platform. The port is built one unit at a time, and this card is one unit: deterministic atan2. The units it builds on are already ported at BASE: `src/scalar.zig` (scalar). Use them as they are; do not edit them. Edit only `src/atan2.zig`.

- `src/atan2.zig`: the file you write. At BASE every function in it fails.
- `src/scalar.zig`: the scalar unit, complete.
- `tests/driver_atan2.zig`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/run.zig` and `tests/util.zig`: the vector runner and the drivers' token helpers. Do not edit them.
- `vectors/atan2.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENSE-fixed`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

**Input domain.** Each raw argument, `y` and `x`, is between `-9223372036854775807` and `9223372036854775807`, inclusive. BASE defines `scalar.min_value` and `scalar.max_value` as these symmetric limits. Callers supply values in this interval, so either signed magnitude fits in `i64`. The card specifies no result for `-9223372036854775808` in either position.

**Rounding.** Preserve the stated order. Each quotient truncates toward zero. Each signed arithmetic right shift takes the floor, including for a negative nonmultiple of the divisor. In the final conversion to Q48.16 an exact half rounds toward positive infinity, including for negative angles.

A deterministic `atan2` on Q48.16 `fixed` values (raw signed 64-bit integers; `r` stands for `r / 65536`), evaluated in Q32.32 integers, where `r` stands for `r / 2^32`. The result must be bit-identical to the following procedure. The scalar unit (`abs`, `min`, `max`) is supplied at BASE.

Q32.32 helpers. Compute intermediates exactly (at least 128 bits) and wrap the results of `q32mul` and `q32div` to signed 64 bits (two's complement). Every other sum and difference below stays inside the signed 64-bit range, so it needs no wrap:

- `q32mul(a, b) = (a * b) >> 32`, arithmetic shift (floor).
- `q32div(a, b) = (a * 2^32) / b`, truncated toward zero.
- `q32_to_fix(a) = (a + 32768) >> 16` (arithmetic shift).
- `Q32_PI = 13493037705`, `Q32_HALF_PI = 6746518852`.

**atan2(y, x)**, in radians as a `fixed`:

1. If `x == 0` and `y == 0`, return `0`.
2. `ax = abs(x)`, `ay = abs(y)`, `mx = max(ay, ax)`, `mn = min(ay, ax)`.
3. `a = q32div(mn, mx)`.
4. `s = q32mul(a, a)`, `c = q32mul(s, a)`, `q = q32mul(s, s)`.
5. `r = q32mul(106688212, q) + 802360794`; `t = q32mul(-404147609, q) - 1426490580`.
6. `r = q32mul(r, s) + t`; then `r = q32mul(r, c) + a`.
7. If `ay > ax`, `r = Q32_HALF_PI - r`. Then if `x < 0`, `r = Q32_PI - r`. Then if `y < 0`, `r = -r`.
8. Return `q32_to_fix(r)`.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`src/scalar.zig` (scalar):

```zig
// Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
// Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.

//! Q48.16 scalar arithmetic: a fixed value is a signed 64-bit raw integer r standing for r / 65536.

const std = @import("std");

pub const one: i64 = 65536;
pub const half: i64 = 32768;
/// MAX: 2^63 - 1.
pub const max_value: i64 = std.math.maxInt(i64);
/// MIN: -(2^63 - 1), not -2^63.
pub const min_value: i64 = -std.math.maxInt(i64);

/// The standard's mul: the rounded product, wrapped to 64 bits.
pub fn mul(a: i64, b: i64) i64 {
    _ = a;
    _ = b;
    return 0;
}

/// The standard's div: the truncated quotient, saturated.
pub fn div(a: i64, b: i64) i64 {
    _ = a;
    _ = b;
    return 0;
}

/// The standard's muldiv: a * b / c with one truncation, saturated.
pub fn mulDiv(a: i64, b: i64, c: i64) i64 {
    _ = a;
    _ = b;
    _ = c;
    return 0;
}

/// The standard's add_sat.
pub fn addSaturate(a: i64, b: i64) i64 {
    _ = a;
    _ = b;
    return 0;
}

/// The standard's sub_sat.
pub fn subSaturate(a: i64, b: i64) i64 {
    _ = a;
    _ = b;
    return 0;
}

pub fn abs(a: i64) i64 {
    _ = a;
    return 0;
}

pub fn min(a: i64, b: i64) i64 {
    _ = a;
    _ = b;
    return 0;
}

pub fn max(a: i64, b: i64) i64 {
    _ = a;
    _ = b;
    return 0;
}

pub fn clamp(a: i64, lower: i64, upper: i64) i64 {
    _ = a;
    _ = lower;
    _ = upper;
    return 0;
}

/// The standard's from_int.
pub fn fromInt(i: i64) i64 {
    _ = i;
    return 0;
}

/// The standard's trunc_to_int.
pub fn truncToInt(a: i64) i32 {
    _ = a;
    return 0;
}

/// The standard's floor_to_int.
pub fn floorToInt(a: i64) i32 {
    _ = a;
    return 0;
}

/// The standard's round_to_int.
pub fn roundToInt(a: i64) i32 {
    _ = a;
    return 0;
}

pub fn floor(a: i64) i64 {
    _ = a;
    return 0;
}

pub fn ceil(a: i64) i64 {
    _ = a;
    return 0;
}
```

## THE INTERFACE

This is `src/atan2.zig` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```zig
// Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
// Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.

//! Deterministic atan2.

const scalar = @import("scalar.zig"); // abs, min, max (supplied at BASE)

/// atan2(y, x) in radians, raw Q48.16.
pub fn atan2(y: i64, x: i64) i64 {
    _ = y;
    _ = x;
    return 0;
}
```

- The compiler is Zig 0.17.x; its standard library differs from older releases (for example `std.ArrayList(T)` is unmanaged), so check signatures against 0.17.
- `check.sh` builds with `zig build-exe` (Debug mode, caches in `.zig-cache/` of the tree) three modules: the runner `tests/run.zig` (root), the driver as module `driver`, and the unit as a module named after its file (`exp_log` for `src/exp_log.zig`) whose root directory is `src/`; then it runs the result over the vector file.
- Files in `src/` import each other by relative path, e.g. `const scalar = @import("scalar.zig");`.
- Zig rejects unused function parameters and unused local variables, and also a discard (`_ = x;`) of a parameter that is used: the skeleton discards every parameter, so remove a parameter's `_ = name;` line when you use it.
- A local variable or parameter may not have the same name as a declaration (a function or constant) in an enclosing scope.
- Integer overflow panics in Debug mode: compute exact intermediates in `i128`/`u128` (`@as(i128, a) * b`), narrow with `@truncate` where the standard says wrap and `@intCast` where the value is known to fit, and use `+%`, `-%`, `*%` for wrapping 64-bit arithmetic.
- `/` on signed runtime integers does not compile: use `@divTrunc` (toward zero) or `@divFloor`; `>>` on a signed integer is an arithmetic shift, and the shift amount must have the log2 type of the operand (`u6` for 64-bit, `u7` for 128-bit), e.g. `x >> @intCast(n)`.
- Zig 0.17 has no `**` array-repetition operator (`[_]u8{0} ** 4` does not compile): fill an array with `@splat`, e.g. `const zeros: [256]bool = @splat(false);`.
- A panic (integer overflow, an out-of-bounds index, unreachable) aborts the whole run rather than failing one line, and a run that does not finish never passes: avoid them.

## PUBLIC VECTORS

`vectors/atan2.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

`atan2 Y X` replies `atan2(Y, X)`; arguments and reply are decimal raw integers.

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Zig 0.17.x (0.17.1 on the test host; standard library only). Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
