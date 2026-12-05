---
language: lua2
library: fixed
unit: trig
slot: port-fixed-trig
base: 404aad6759b8a220c1b8ed335d0e7f7e4fee09f1
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/fixed
revision: 1
owned: fixed/trig.lua
base_files_sha256: d3a024dd2a884213ebc2ad727005b056ebcddce566f54d835a3633d44d84a56f
cases_sha256: 2940a600ed2909e24a7549d3f78f64eb1487467db800dfca81f541d278a0e213
---
tier: pro
BASE: 404aad6759b8a220c1b8ed335d0e7f7e4fee09f1
PATHS: fixed/trig.lua
NEEDS: none
TEST: sh check.sh trig vectors/trig.vec
DONE-WHEN: sh check.sh trig vectors/trig.vec
TAGS: lang=lua2 port=fixed unit=trig surface=port base_sha=404aad6759b8a220c1b8ed335d0e7f7e4fee09f1

# fixed port, unit trig, in Lua

The language is Lua 5.4. `lua2` in this card's labels is the benchmark's name for its second Lua slot and does not mean Lua 2.

## THE REPOSITORY

The tree at BASE is a Lua port of `fixed`, a deterministic fixed-point maths library in C (mas-bandwidth/fixed, MIT, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude; derived from Box3D by Erin Catto) whose Q48.16 arithmetic is pure integer and bit-identical on every platform. The port is built one unit at a time, and this card is one unit: angle unwinding, sine and cosine (fast and precise). The units it builds on are already ported at BASE: `fixed/scalar.lua` (scalar), `fixed/sqrt.lua` (sqrt). Use them as they are; do not edit them. Edit only `fixed/trig.lua`.

- `fixed/trig.lua`: the file you write. At BASE every function in it fails.
- `fixed/scalar.lua`: the scalar unit, complete.
- `fixed/sqrt.lua`: the sqrt unit, complete.
- `tests/driver_trig.lua`: the driver that turns each vector line into calls on your code. Do not edit it.
- `tests/run.lua`: the vector runner. Do not edit it.
- `vectors/trig.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENSE-fixed`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

Deterministic sine and cosine on Q48.16 `fixed` values (raw signed 64-bit integers; `r` stands for `r / 65536`), evaluated in Q32.32 (`r` stands for `r / 2^32`) and, for the precise variant, Q2.62. Results must be bit-identical to the procedures below. The scalar unit (`div`, `ONE`, `HALF`) and the sqrt unit (`isqrt`) are supplied at BASE.

Where values wrap. Compute every intermediate exactly (at least 128 bits). Wrap to signed 64 bits (reduce modulo `2^64` into the two's-complement range) in exactly these places: the results of `q32mul` and `q32div`, the result of `unwind`, and the Q32.32 angle `x` in step 1 of `cossin`. Every other sum, difference and product below stays inside the signed 64-bit range for every input, and `q32_to_fix` never overflows, so they need no wrap. `>>` is an arithmetic shift (floor).

Helpers:

- `q32mul(a, b) = (a * b) >> 32`; `q32div(a, b) = (a * 2^32) / b` truncated toward zero.
- `q32sqrt(a) = 0` if `a <= 0`, else the sqrt unit's `isqrt(hi, lo)` (declared in the sqrt file listed under THE UNITS YOU BUILD ON, usually as `isqrt128`, `fix_isqrt128` or similar: floor of the square root of the unsigned 128-bit value `hi * 2^64 + lo`) with `hi = a >> 32` and `lo = (a << 32) mod 2^64`.
- `q32_to_fix(a) = (a + 32768) >> 16`.
- `Q32_PI = 13493037705`, `Q32_HALF_PI = 6746518852`, `PI2 = 42389628127` (pi squared), `FIVE_PI2 = 211948140636`, `TWO_PI_FIX = 411775`, `Q62_HALF_PI = 7244019458077122842`.

**unwind(a)**, the angle brought into about `[-pi, pi]`: `n = (div(a, TWO_PI_FIX) + HALF) >> 16` (with the scalar unit's saturating `div`); return `a - n * TWO_PI_FIX`, computed exactly and then wrapped. (`div(a, TWO_PI_FIX)` is at most about `0.16 * |a|`, so `n` itself always fits in 64 bits.)

`cossin` and `cossin_precise` each return the pair `(cosine, sine)` of raw Q48.16 values.

**cossin(a)** returns `(cosine, sine)`:

1. `x = unwind(a) * 65536`, wrapped (the Q32.32 angle); clamp `x` to `[-Q32_PI, Q32_PI]`.
2. Cosine: if `x < -Q32_HALF_PI`, let `y = x + Q32_PI`; if `x > Q32_HALF_PI`, let `y = x - Q32_PI`; in both cases `y2 = q32mul(y, y)` and `c = -q32div(PI2 - 4 * y2, PI2 + y2)`. Otherwise `y2 = q32mul(x, x)` and `c = q32div(PI2 - 4 * y2, PI2 + y2)`.
3. Sine: if `x < 0`, `y = x + Q32_PI`, `u = q32mul(y, Q32_PI - y)`, `s = -q32div(16 * u, FIVE_PI2 - 4 * u)`; otherwise `u = q32mul(x, Q32_PI - x)`, `s = q32div(16 * u, FIVE_PI2 - 4 * u)`.
4. `mag = q32sqrt(q32mul(s, s) + q32mul(c, c))`; if `mag > 0`, `c = q32div(c, mag)` and `s = q32div(s, mag)`.
5. Return `(q32_to_fix(c), q32_to_fix(s))`.

**cossin_precise(a)** returns `(cosine, sine)`:

1. `X = a * 2^46`, exact (128-bit; the angle in Q2.62).
2. `k = (X - Q62_HALF_PI / 2) / Q62_HALF_PI` if `X < 0`, else `(X + Q62_HALF_PI / 2) / Q62_HALF_PI`, with `Q62_HALF_PI / 2 = 3622009729038561421` and both divisions truncating toward zero.
3. `r62 = X - k * Q62_HALF_PI`, computed exactly; its magnitude is at most about `pi/4 * 2^62`, so it always fits signed 64 bits. `r = (r62 + 2^29) >> 30`; `r2 = q32mul(r, r)`.
4. `s = 108`; then for each of `11836, 852176, 35791394, 715827883, 2^32` in that order, `s = coefficient - q32mul(r2, s)`; then `s = q32mul(r, s)`.
5. `c = 9`; then for each of `1184, 106522, 5965232, 178956971, 2147483648, 2^32` in order, `c = coefficient - q32mul(r2, c)`.
6. `sr = q32_to_fix(s)`, `cr = q32_to_fix(c)`, `quadrant = k mod 4` (in 0 to 3, also for negative `k`, as the low two bits of `k` in two's complement).
7. Quadrant 0: `(cr, sr)`; 1: `(-sr, cr)`; 2: `(-cr, -sr)`; 3: `(sr, -cr)`.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`fixed/scalar.lua` (scalar):

```lua
-- Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
-- Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
-- Q48.16 scalar arithmetic: a fixed value is a Lua integer (signed 64-bit) holding the raw r,
-- which stands for r / 65536.
local M = {}

M.ONE = 65536
M.HALF = 32768
M.MAX = math.maxinteger -- 2^63 - 1
M.MIN = -math.maxinteger -- -(2^63 - 1), not math.mininteger

-- The brief's mul: rounded product, wrapped to 64 bits.
function M.mul(a, b)
  error("not implemented")
end

-- The brief's div: truncated quotient, saturated.
function M.div(a, b)
  error("not implemented")
end

-- The brief's muldiv: a * b / c with one truncation, saturated.
function M.mul_div(a, b, c)
  error("not implemented")
end

-- The brief's add_sat.
function M.add_saturate(a, b)
  error("not implemented")
end

-- The brief's sub_sat.
function M.sub_saturate(a, b)
  error("not implemented")
end

function M.abs(a)
  error("not implemented")
end

function M.min(a, b)
  error("not implemented")
end

function M.max(a, b)
  error("not implemented")
end

function M.clamp(a, lower, upper)
  error("not implemented")
end

function M.from_int(i)
  error("not implemented")
end

function M.trunc_to_int(a)
  error("not implemented")
end

function M.floor_to_int(a)
  error("not implemented")
end

function M.round_to_int(a)
  error("not implemented")
end

function M.floor(a)
  error("not implemented")
end

function M.ceil(a)
  error("not implemented")
end

return M
```

`fixed/sqrt.lua` (sqrt):

```lua
-- Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
-- Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
-- Exact integer square roots.
local M = {}

-- The brief's isqrt: floor(sqrt(hi * 2^64 + lo)). hi, lo and the result are unsigned 64-bit
-- values held in Lua integers (the same 64 bits, so values at or above 2^63 appear negative).
function M.isqrt128(hi, lo)
  error("not implemented")
end

-- The brief's sqrt: the square root of a Q48.16 value, rounded toward zero; 0 for a <= 0.
function M.sqrt(a)
  error("not implemented")
end

return M
```

## THE INTERFACE

This is `fixed/trig.lua` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```lua
-- Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
-- Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
-- Deterministic angle unwinding, cosine and sine.
local scalar = require("fixed.scalar") -- supplied at BASE: HALF, ONE, div
local sqrt = require("fixed.sqrt") -- supplied at BASE: isqrt128

local M = {}

-- The brief's unwind.
function M.unwind_angle(radians)
  error("not implemented")
end

-- The brief's cossin: returns two values, cosine and sine.
function M.cos_sin(radians)
  error("not implemented")
end

-- The brief's cossin_precise: returns two values, cosine and sine.
function M.cos_sin_precise(radians)
  error("not implemented")
end

return M
```

- Each module is a file under `fixed/` that returns its table; modules load each other with `require("fixed.<module>")` (the runner puts the tree root on `package.path`).
- Every raw value is a Lua integer: 64-bit two's complement, and `+`, `-`, `*` and `<<` wrap modulo 2^64, which is exactly the standard's "wrap". An unsigned 64-bit value is held as the same 64 bits (at or above 2^63 it appears negative): compare unsigned with `math.ult`.
- `>>` is a logical shift (zero fill), not arithmetic; `//` floors and `%` takes the divisor's sign; there is no truncating division operator. `/` always gives a float: never use it, or `math.sqrt`, on raws.
- There is no 128-bit type: an exact product of two 64-bit values must be built from 32-bit halves (high and low 64-bit words), and a 128-bit dividend divided with your own long division.
- `check.sh` runs `lua tests/run.lua <unit> <vector file>` from the root of the tree.

## PUBLIC VECTORS

`vectors/trig.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

Every argument and reply is a decimal raw integer. `unwind A` replies `unwind(A)`; `cossin A` replies `COSINE SINE` from `cossin(A)`; `cossin_precise A` replies `COSINE SINE` from `cossin_precise(A)`.

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Lua 5.4, standard library only. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
