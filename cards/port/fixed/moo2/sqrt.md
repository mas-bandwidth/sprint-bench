---
language: moo2
library: fixed
unit: sqrt
slot: port-fixed-sqrt
base: 4abeb54028bdb4274e90201226dcd24cf99ece3f
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/fixed
revision: 1
owned: fixed/sqrt.moo
base_files_sha256: 0fad258fe8c881a09cc2961863e1f7fec9dc16816701b001a1bc082c65d59cab
cases_sha256: 34164dcb5b3fb3c9f369d695b13e98ae2c9de9de21d1af407dcde64560d3d387
---
tier: pro
BASE: 4abeb54028bdb4274e90201226dcd24cf99ece3f
PATHS: fixed/sqrt.moo
NEEDS: none
TEST: sh check.sh sqrt vectors/sqrt.vec
DONE-WHEN: sh check.sh sqrt vectors/sqrt.vec
TAGS: lang=moo2 port=fixed unit=sqrt surface=port base_sha=4abeb54028bdb4274e90201226dcd24cf99ece3f

# fixed port, unit sqrt, in Moo

The language is moo 1.3.0. `moo2` in this card's labels is the benchmark's name for its second moo slot and does not mean a moo version 2.

## THE REPOSITORY

The tree at BASE is a Moo port of `fixed`, a deterministic fixed-point maths library in C (mas-bandwidth/fixed, MIT, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude; derived from Box3D by Erin Catto) whose Q48.16 arithmetic is pure integer and bit-identical on every platform. The port is built one unit at a time, and this card is one unit: exact integer and fixed-point square roots. It builds on no other unit. Edit only `fixed/sqrt.moo`.

- `fixed/sqrt.moo`: the file you write. At BASE every function in it fails.
- `tests/driver_sqrt.moo`: the driver that turns each vector line into calls on your code. Do not edit it.
- `fixed/int.moo`: `Int`, signed integers of unbounded size on 16-bit limbs, used for every raw value (Q48.16, Q32.32, Q2.30, Q2.62 and their 64-bit and 128-bit intermediates). Its header comment lists its operations. Do not edit it.
- `tests/run.moo`: the vector runner. Do not edit it.
- `vectors/sqrt.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENSE-fixed`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

Square roots on integers, exact. `fixed` values are Q48.16 raw signed 64-bit integers (`r` stands for `r / 65536`).

- **isqrt(hi, lo)**: `hi` and `lo` are unsigned 64-bit integers forming the unsigned 128-bit value `n = hi * 2^64 + lo`. The result is `floor(sqrt(n))`, the largest integer `r` with `r * r <= n`; it always fits in an unsigned 64-bit integer. The answer must be exact for every `n` (a floating-point square root is at best a starting guess that must then be corrected).
- **sqrt(a)**: `0` if `a <= 0`. Otherwise `isqrt` of `a * 65536` (exactly: the 128-bit value `a << 16`), returned as a `fixed`. This is the square root of the Q48.16 number rounded toward zero to Q48.16.

## THE INTERFACE

This is `fixed/sqrt.moo` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```lua
-- Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
-- Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
-- Exact integer square roots.
local Int = require("./int") -- supplied at BASE: unbounded integers (see fixed/int.moo)

local M = {}

-- The brief's isqrt: floor(sqrt(hi * 2^64 + lo)). hi, lo and the result are Ints holding
-- unsigned 64-bit values (0 to 2^64 - 1).
function M.isqrt128(hi, lo)
  error("not implemented")
end

-- The brief's sqrt: the square root of a Q48.16 value (an Int), rounded toward zero, as an Int;
-- 0 for a <= 0.
function M.sqrt(a)
  error("not implemented")
end

return M
```

- Each module is a file under `fixed/` that returns its table; modules load each other with relative paths, `require("./<module>")` (no `.moo` suffix).
- A moo `number` is Q48.16 fixed point, not a 64-bit integer: integers are exact only below 2^47 in magnitude and arithmetic saturates instead of wrapping, so it cannot hold a raw value. Every raw value is an `Int` (`fixed/int.moo`): unbounded like a Python int, so it never wraps on its own; reduce with `Int.wrap64` wherever the standard says wrap. Make constants with `Int.parse("7244019458077122842")` (decimal text) or `Int.from(n)` (n below 2^47); `tonumber` of a 19-digit decimal is not exact.
- `Int` operators `+ - *`, `//` (floor), `%` (floor) and unary minus accept a plain moo integer on either side. Truncating division is `Int.tdiv`; shifts are `Int.shl` and `Int.shr` (arithmetic, flooring); bitwise operations are `Int.band`, `Int.bor`, `Int.bxor` and `Int.bnot` on the two's complement form. The comparisons `<`, `<=`, `>`, `>=` and `==` work between two Ints, never between an Int and a plain number: `x == 0` with an Int `x` is always false and `x < 0` is an error, so compare with `Int.ZERO` or `Int.from(n)`, or use `Int.sign`, `Int.is_zero` or `Int.lt`/`Int.eq` (which also take plain integers).
- Several results are returned as multiple values. `ipairs`, `pairs`, `table.insert`, `table.concat`, compound assignment (`x += 1`) and `continue` are available; `goto` is not.
- moo has no file I/O: `check.sh` wraps the vector file into `build/vectors.moo` and runs `moo tests/run.moo -a <unit> <vector file>` from the root of the tree.

## PUBLIC VECTORS

`vectors/sqrt.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

Every argument and reply is a decimal integer. `sqrt A` replies `sqrt(A)`; `isqrt HI LO` replies `isqrt(HI, LO)` (`HI` and `LO` are unsigned 64-bit).

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: moo 1.3.0 (a Luau fork with Q48.16 fixed-point numbers), standard library only. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
