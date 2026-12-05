---
language: odin
library: fixed
unit: scalar
slot: port-fixed-scalar
base: e00655a2adee15a3a93234a415ae7843fd05430a
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/fixed
revision: 1
owned: fixed/scalar/scalar.odin
base_files_sha256: f353014858a149b5a9579c1bb4e15dcb582589e6a81486d5e40f79ccc5a19f49
cases_sha256: a6e86e619c8f8517da5e9c55293b13a1fda454d7d13047b8ad7ad6e553f3e120
---
tier: pro
BASE: e00655a2adee15a3a93234a415ae7843fd05430a
PATHS: fixed/scalar/scalar.odin
NEEDS: none
TEST: sh check.sh scalar vectors/scalar.vec
DONE-WHEN: sh check.sh scalar vectors/scalar.vec
TAGS: lang=odin port=fixed unit=scalar surface=port base_sha=e00655a2adee15a3a93234a415ae7843fd05430a

# fixed port, unit scalar, in Odin

## THE REPOSITORY

The tree at BASE is a Odin port of `fixed`, a deterministic fixed-point maths library in C (mas-bandwidth/fixed, MIT, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude; derived from Box3D by Erin Catto) whose Q48.16 arithmetic is pure integer and bit-identical on every platform. The port is built one unit at a time, and this card is one unit: Q48.16 scalar arithmetic and conversions. It builds on no other unit. Edit only `fixed/scalar/scalar.odin`.

- `fixed/scalar/scalar.odin`: the file you write. At BASE every function in it fails.
- `tests/driver_scalar.odin`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/run.odin` and `tests/util.odin`: the vector runner and the drivers' token helpers (package `main`, with the driver). Do not edit them.
- `vectors/scalar.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENSE-fixed`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

A `fixed` value is a signed 64-bit integer holding a Q48.16 number: the raw integer `r` stands for `r / 65536`. `ONE = 65536`, `HALF = 32768`, `MAX = 2^63 - 1` and `MIN = -(2^63 - 1)` (note: not `-2^63`). Every input in the vectors is a raw value in `[MIN, MAX]`. "Exact" below means computed on unbounded integers (at least 128 bits); "wrap" means reduce modulo `2^64` into the signed 64-bit range (two's complement).

- **mul(a, b)**: `(a * b + HALF) >> 16`, exact, with `>>` an arithmetic shift (floor division by 65536), then wrap. There is no saturation: an out-of-range product wraps.
- **div(a, b)**: if `b == 0`: `MAX` when `a > 0`, `MIN` when `a < 0`, `0` when `a == 0`. Otherwise `q = (a * 65536) / b`, exact, truncated toward zero; `MAX` if `q > MAX`, `MIN` if `q < MIN`, else `q`.
- **muldiv(a, b, c)**: `p = a * b`, exact. If `c == 0`: `0` when `p == 0`, `MIN` when `p < 0`, else `MAX`. Otherwise `q = p / c` truncated toward zero, saturated to `[MIN, MAX]` as in `div`.
- **add_sat(a, b)**: if `b > 0` and `a > MAX - b`: `MAX`; if `b < 0` and `a < MIN - b`: `MIN`; else `a + b`.
- **sub_sat(a, b)**: if `b < 0` and `a > MAX + b`: `MAX`; if `b > 0` and `a < MIN + b`: `MIN`; else `a - b`.
- **abs(a)**, **min(a, b)**, **max(a, b)**: as usual. **clamp(a, lower, upper)** (`lower <= upper`): `lower` if `a < lower`, else `upper` if `upper < a`, else `a`.
- **from_int(i)**: `i * 65536`, wrapped (the vectors keep `|i| < 2^47`).
- **trunc_to_int(a)**: `a / 65536` truncated toward zero. **floor_to_int(a)**: `a >> 16` (toward negative infinity). **round_to_int(a)**: `(a + HALF) >> 16`. These three return a 32-bit integer; the vectors only use inputs with `|a| < 2^46`, so the result fits and `a + HALF` cannot wrap.
- **floor(a)**: `a` with its low 16 bits cleared (`a & ~65535`, two's complement). For `a = MIN` this is `-2^63`, one below `MIN`: return it as it is. **ceil(a)**: `(a + 65535)` wrapped, then its low 16 bits cleared: at the very top of the range the add wraps and the result is negative, and that wrapped result is the answer.

## THE INTERFACE

This is `fixed/scalar/scalar.odin` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```odin
// Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
// Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.

// Q48.16 scalar arithmetic: a fixed value is a signed 64-bit raw integer r standing for r / 65536.
package scalar

ONE :: i64(65536)
HALF :: i64(32768)
// 2^63 - 1.
MAX :: i64(0x7FFF_FFFF_FFFF_FFFF)
// -(2^63 - 1), not -2^63.
MIN :: -MAX

// The standard's mul: the rounded product, wrapped to 64 bits.
mul :: proc(a, b: i64) -> i64 {
	return 0
}

// The standard's div: the truncated quotient, saturated.
div :: proc(a, b: i64) -> i64 {
	return 0
}

// The standard's muldiv: a * b / c with one truncation, saturated.
mul_div :: proc(a, b, c: i64) -> i64 {
	return 0
}

// The standard's add_sat.
add_saturate :: proc(a, b: i64) -> i64 {
	return 0
}

// The standard's sub_sat.
sub_saturate :: proc(a, b: i64) -> i64 {
	return 0
}

abs :: proc(a: i64) -> i64 {
	return 0
}

min :: proc(a, b: i64) -> i64 {
	return 0
}

max :: proc(a, b: i64) -> i64 {
	return 0
}

clamp :: proc(a, lower, upper: i64) -> i64 {
	return 0
}

from_int :: proc(i: i64) -> i64 {
	return 0
}

trunc_to_int :: proc(a: i64) -> i32 {
	return 0
}

floor_to_int :: proc(a: i64) -> i32 {
	return 0
}

round_to_int :: proc(a: i64) -> i32 {
	return 0
}

floor :: proc(a: i64) -> i64 {
	return 0
}

ceil :: proc(a: i64) -> i64 {
	return 0
}
```

- Each unit is its own package in its own directory under `fixed/` (`fixed/exp_log/` is package `exp_log`). `check.sh` builds the package `tests/` (the runner, the driver and their helpers, package `main`) with `odin build tests -collection:fixed=fixed`, so packages import each other as `import "fixed:scalar"` and are used as `scalar.mul(...)`.
- Integer arithmetic wraps silently on overflow, and converting an integer to a narrower type (`i64(x)` for an `i128` x) keeps the low bits: compute exact intermediates in `i128`/`u128` and convert back where the standard says wrap. `/` on integers truncates toward zero; `>>` on a signed integer is an arithmetic shift; shift counts must be unsigned (`x >> uint(n)`).
- The scalar package declares procedures named `abs`, `min`, `max` and `clamp`; inside that package they hide the built-ins of the same names (elsewhere the built-ins are unaffected, and the package's are `scalar.abs` and so on).
- Multiple results are returned as a list (`return c, s`) and received as `c, s := trig.cossin(a)`.
- A panic (for example an out-of-range index) aborts the whole run rather than failing one line, and a run that does not finish never passes: avoid it.

## PUBLIC VECTORS

`vectors/scalar.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

Every argument and reply is a decimal raw integer. Each request `OP ARGS...` calls the function of the same name in THE STANDARD with those arguments and replies with its result: `mul A B`, `div A B`, `muldiv A B C`, `add_sat A B`, `sub_sat A B`, `abs A`, `min A B`, `max A B`, `clamp A LOWER UPPER`, `from_int I`, `trunc_to_int A`, `floor_to_int A`, `round_to_int A`, `floor A`, `ceil A`.

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Odin dev-2026-11 (core and base collections only). Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
