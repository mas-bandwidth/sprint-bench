---
language: go2
library: fixed
unit: atan2
slot: port-fixed-atan2
base: 7b64949beb3502b9e17a77ab41d6a8770d0ba373
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/fixed
revision: 3
owned: atan2.go
base_files_sha256: ae91973f835dc7fff0df24242b9bf46d07ae22f81053ac25aeeb34666a9f4a60
cases_sha256: 0de0f8f41c5e9aa62054d1ad18a8eb24129779df6bae1ad9bf5d557e2dcb4ddc
---
tier: pro
BASE: 7b64949beb3502b9e17a77ab41d6a8770d0ba373
PATHS: atan2.go
NEEDS: none
TEST: sh check.sh atan2 vectors/atan2.vec
DONE-WHEN: sh check.sh atan2 vectors/atan2.vec
TAGS: lang=go2 port=fixed unit=atan2 surface=port base_sha=7b64949beb3502b9e17a77ab41d6a8770d0ba373

# fixed port, unit atan2, in Go

## THE REPOSITORY

The tree at BASE is a Go port of `fixed`, a deterministic fixed-point maths library in C (mas-bandwidth/fixed, MIT, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude; derived from Box3D by Erin Catto) whose Q48.16 arithmetic is pure integer and bit-identical on every platform. The port is built one unit at a time, and this card is one unit: deterministic atan2. The units it builds on are already ported at BASE: `scalar.go` (scalar). Use them as they are; do not edit them. Edit only `atan2.go`.

- `atan2.go`: the file you write. At BASE every function in it fails.
- `scalar.go`: the scalar unit, complete.
- `cmd/vectors/driver_atan2.go`: the driver that turns each vector line into calls on your code. Do not edit it.
- `go.mod` (module `fixed`) and `cmd/vectors/main.go`: the module file and the vector runner. Do not edit them.
- `vectors/atan2.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENSE-fixed`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

**Input domain.** Both arguments `y` and `x` range from `-9223372036854775807` through `9223372036854775807`, inclusive. This is the symmetric raw fixed-point range from `MinValue` to `MaxValue` at BASE. The decimal value `-9223372036854775808` lies outside the card's domain in either position. Callers supply in-domain arguments, so their absolute magnitudes fit in `int64`. No special return or panic is required for an out-of-domain call.

**Rounding.** Keep each intermediate rounding step in the order shown. Division truncates toward zero. An arithmetic right shift floors its signed input, including a negative nonmultiple of the divisor. The final conversion rounds a half exactly toward positive infinity for either sign.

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

`scalar.go` (scalar):

```go
// Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
// Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.

// Q48.16 scalar arithmetic: a fixed value is a signed 64-bit raw integer r standing for r / 65536.

package fixed

const (
	One      int64 = 65536
	Half     int64 = 32768
	MaxValue int64 = 1<<63 - 1    // the brief's MAX
	MinValue int64 = -(1<<63 - 1) // the brief's MIN (not -2^63)
)

// Mul is the brief's mul: rounded product, wrapped to 64 bits.
func Mul(a, b int64) int64 {
	panic("not implemented")
}

// Div is the brief's div: truncated quotient, saturated.
func Div(a, b int64) int64 {
	panic("not implemented")
}

// MulDiv is the brief's muldiv: a * b / c with one truncation, saturated.
func MulDiv(a, b, c int64) int64 {
	panic("not implemented")
}

// AddSaturate is the brief's add_sat.
func AddSaturate(a, b int64) int64 {
	panic("not implemented")
}

// SubSaturate is the brief's sub_sat.
func SubSaturate(a, b int64) int64 {
	panic("not implemented")
}

func Abs(a int64) int64 {
	panic("not implemented")
}

func Min(a, b int64) int64 {
	panic("not implemented")
}

func Max(a, b int64) int64 {
	panic("not implemented")
}

func Clamp(a, lower, upper int64) int64 {
	panic("not implemented")
}

// FromInt is the brief's from_int.
func FromInt(i int64) int64 {
	panic("not implemented")
}

// TruncToInt is the brief's trunc_to_int.
func TruncToInt(a int64) int32 {
	panic("not implemented")
}

// FloorToInt is the brief's floor_to_int.
func FloorToInt(a int64) int32 {
	panic("not implemented")
}

// RoundToInt is the brief's round_to_int.
func RoundToInt(a int64) int32 {
	panic("not implemented")
}

func Floor(a int64) int64 {
	panic("not implemented")
}

func Ceil(a int64) int64 {
	panic("not implemented")
}
```

## THE INTERFACE

This is `atan2.go` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```go
// Port of mas-bandwidth/fixed. MIT License, Copyright (c) 2026 Erin Catto, Glenn Fiedler and Rowan Claude.
// Derived from Box3D by Erin Catto. See LICENSE-fixed at the root of this tree.

// Deterministic atan2.

package fixed

// Supplied at BASE: Abs, Min and Max (scalar.go).

// Atan2 is the brief's atan2(y, x), in radians.
func Atan2(y, x int64) int64 {
	panic("not implemented")
}
```

- Every unit file at the root of the tree is in the one package `fixed` (module `fixed`, `go.mod` at the root): files call each other's names directly, with no import. Every package-level name is shared across the files, so a helper you add must not clash with a name in a supplied file.
- Raw values are `int64` (Q48.16, Q32.32), `int32` (Q2.30 and the `*ToInt` results) or `uint64`. Go's `+`, `-`, `*` and `<<` on them wrap modulo 2^64; `/` and `%` truncate toward zero; `>>` on a signed value is arithmetic (floors). Exact 128-bit intermediates need `math/bits` (`Mul64`, `Add64`, `Div64`, which panics when the quotient overflows 64 bits) or `math/big` (`Quo` truncates toward zero, `Rsh` floors).
- `big.Int`'s `Int64()` and `Uint64()` are undefined when the value is out of range: to wrap to 64 bits, mask with 2^64-1 (`new(big.Int).And(x, mask)`) or reduce with `Mod` by 2^64, then take `Uint64()` and convert to `int64`; or use `bits.Mul64`/`bits.Div64` with explicit sign handling.
- Go rejects an unused import or an unused local variable at compile time, and the whole package (with the runner) must compile for any vector line to run.
- `check.sh` runs `go build -o build/vectors ./cmd/vectors` (with `CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-p=2`) and then `build/vectors <unit> <vector file>` from the root of the tree. A panic in a call fails that vector line only.

## PUBLIC VECTORS

`vectors/atan2.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token.

`atan2 Y X` replies `atan2(Y, X)`; arguments and reply are decimal raw integers.

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Go 1.26 or newer, standard library only. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
