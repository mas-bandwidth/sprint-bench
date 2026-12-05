---
language: python2
library: fixed
unit: smoothing
slot: port-fixed-smoothing
base: bbc75fef235f369b60f285a06d577495f413f1f6
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/fixed
revision: 1
owned: fixed/smoothing.py
base_files_sha256: bef93c5080e8978cb596057f23cf9a54036fb7e720f0dfd875fc645f4bfd0967
cases_sha256: a7064d3bab9a30b934f98245bce0c3c5fc090fb6e42b5d2d5105e3e975040b27
---
tier: pro
BASE: bbc75fef235f369b60f285a06d577495f413f1f6
PATHS: fixed/smoothing.py
NEEDS: none
TEST: sh check.sh smoothing vectors/smoothing.vec
DONE-WHEN: sh check.sh smoothing vectors/smoothing.vec
TAGS: lang=python2 port=fixed unit=smoothing surface=port base_sha=bbc75fef235f369b60f285a06d577495f413f1f6

# fixed port, unit smoothing, in Python 3

The language is Python 3 (3.11 or newer). `python2` in this card's labels is the benchmark's name for its second Python slot and does not mean Python 2.

## THE REPOSITORY

The tree at BASE is a Python 3 port of `fixed`, a deterministic fixed-point maths library in C (mas-bandwidth/fixed, MIT, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude; derived from Box3D by Erin Catto) whose Q48.16 arithmetic is pure integer and bit-identical on every platform. The port is built one unit at a time, and this card is one unit: critically damped smoothing. The units it builds on are already ported at BASE: `fixed/scalar.py` (scalar). Use them as they are; do not edit them. Edit only `fixed/smoothing.py`.

- `fixed/smoothing.py`: the file you write. At BASE every function in it fails.
- `fixed/scalar.py`: the scalar unit, complete.
- `tests/driver_smoothing.py`: the driver that turns each vector line into calls on your code. Do not edit it.
- `vectors/smoothing.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENSE-fixed`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

Critically damped smoothing on Q48.16 `fixed` values (raw signed 64-bit integers; `r` stands for `r / 65536`): a value follows a target with a velocity, over a time step. Results must be bit-identical to the procedure below. The scalar unit (`mul`, `div`, `abs`, `ONE`) is supplied at BASE; plain `+`, `-` and `*` below are 64-bit integer operations (the vectors keep them in range).

`PI = 205887` (pi in Q48.16).

**smooth(current, target, velocity, smooth_time, dt)** returns `(value, new_velocity)`:

1. If `smooth_time <= 0`, return `(target, velocity)` (velocity unchanged).
2. If `dt <= 0`, return `(current, velocity)`.
3. `omega = div(2 * PI, smooth_time)`.
4. `one_plus = ONE + mul(omega, dt)`; `denominator = mul(one_plus, one_plus)`.
5. `spring = mul(mul(mul(omega, omega), dt), current - target)`.
6. `new_velocity = div(velocity - spring, denominator)`.
7. Return `(current + mul(new_velocity, dt), new_velocity)`.

**smooth_updown(current, target, velocity, time_up, time_down, dt)**: `smooth` with `smooth_time = time_up` when `abs(target) >= abs(current)`, otherwise `time_down`.

## THE UNITS YOU BUILD ON

At BASE these files hold complete, working implementations. Below is each one's interface: its declarations exactly as that unit's own card shows them, with the card's stub bodies (the real bodies are in the files):

`fixed/scalar.py` (scalar):

```python
# Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
# Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
"""Q48.16 scalar arithmetic: a fixed value is a signed 64-bit raw integer r standing for r / 65536."""

FIX_ONE = 65536
FIX_HALF = 32768
FIX_MAX = 2**63 - 1
FIX_MIN = -(2**63 - 1)


def fix_mul(a: int, b: int) -> int:
    """The brief's mul: rounded product, wrapped to 64 bits."""
    raise NotImplementedError


def fix_div(a: int, b: int) -> int:
    """The brief's div: truncated quotient, saturated."""
    raise NotImplementedError


def fix_mul_div(a: int, b: int, c: int) -> int:
    """The brief's muldiv: a * b / c with one truncation, saturated."""
    raise NotImplementedError


def fix_add_saturate(a: int, b: int) -> int:
    raise NotImplementedError


def fix_sub_saturate(a: int, b: int) -> int:
    raise NotImplementedError


def fix_abs(a: int) -> int:
    raise NotImplementedError


def fix_min(a: int, b: int) -> int:
    raise NotImplementedError


def fix_max(a: int, b: int) -> int:
    raise NotImplementedError


def fix_clamp(a: int, lower: int, upper: int) -> int:
    raise NotImplementedError


def fix_from_int(i: int) -> int:
    raise NotImplementedError


def fix_trunc_to_int(a: int) -> int:
    raise NotImplementedError


def fix_floor_to_int(a: int) -> int:
    raise NotImplementedError


def fix_round_to_int(a: int) -> int:
    raise NotImplementedError


def fix_floor(a: int) -> int:
    raise NotImplementedError


def fix_ceil(a: int) -> int:
    raise NotImplementedError
```

## THE INTERFACE

This is `fixed/smoothing.py` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```python
# Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
# Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.
"""Critically damped smoothing."""
from typing import Tuple

from fixed.scalar import FIX_ONE, fix_abs, fix_div, fix_mul  # noqa: F401  (supplied at BASE)

FIX_PI = 205887


def fix_smooth_critically_damped(current: int, target: int, velocity: int, smooth_time: int, dt: int) -> Tuple[int, int]:
    """(value, new_velocity): the brief's smooth."""
    raise NotImplementedError


def fix_smooth_critically_damped_up_down(current: int, target: int, velocity: int, time_up: int, time_down: int,
                                         dt: int) -> Tuple[int, int]:
    """(value, new_velocity): the brief's smooth_updown."""
    raise NotImplementedError
```

- The package is `fixed/` (with `__init__.py`); modules import each other as `from fixed.<module> import ...`.
- Python integers are unbounded: wrap a result to signed 64 bits explicitly where the standard says wrap (for example `((x + 2**63) % 2**64) - 2**63`), and use `//` or `>>` only where the standard asks for flooring; truncation toward zero needs care with negative operands.
- `check.sh` runs `python3 -B tests/run.py <unit> <vector file>` from the root of the tree.

## PUBLIC VECTORS

`vectors/smoothing.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

Every argument and reply is a decimal raw integer. `pi` replies the constant `PI` (205887). `smooth CURRENT TARGET VELOCITY SMOOTH_TIME DT` replies `VALUE NEW_VELOCITY` from `smooth`; `smooth_updown CURRENT TARGET VELOCITY TIME_UP TIME_DOWN DT` replies `VALUE NEW_VELOCITY` from `smooth_updown`.

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Python 3.11 or newer (Python 3, never Python 2), standard library only. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
