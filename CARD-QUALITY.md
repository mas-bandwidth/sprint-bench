# Card quality: defect classes and the checks that catch them

A card fails in one of the ways below. The checks run cheapest first, and a check stops at the
first failure:

1. **Mechanical lint**: string and tree checks against the pinned BASE. No model, takes seconds.
2. **Cold read**: a cheap model gets only the rendered brief and a BASE export, and lists every fact
   that is missing, ambiguous or contradicted at BASE.
3. **Reference**: a heavy model gets only the brief and a scratch BASE export, and must turn both the
   gate and the referee green. It reports every fact it needed that the brief does not give.
4. **Referee audit**: compare the referee's cases with the pinned spec.

The scale of the problem: all 17 of the 17 original ranged-integer briefs were defective. Most of
the defects were class A, B, C or D.

| class | defect | examples seen | check that catches it |
|---|---|---|---|
| A | **Interface typed from memory**: wrong function names, signatures or statuses, or refusal names that were made up | GDScript ranged integers called `_write_<Type>(w,value)` / `_read_<Type>(r)` where `codec.go` at BASE emits `Write<Type>(w,v)->bool` / `_read_<Type>(r,v)->bool`; `SchemaResult.err` where the runtime has `ok`, `invalid` and `refused`; Odin refusal names before `Packet_Error` was pinned; ledger-private refusal names (`wire`, `range`, `interior_null`) used in place of the conformance corpus's tokens | lint: every identifier, status and refusal token in the brief must `git grep -w` at BASE in the named file; refusal tokens must be cited to a corpus file:line |
| B | **Cited paths or spec sections absent at BASE** | `trial-driver.py` named by the referee step but absent; `docs/PORTING.md` and the language page cited for Kotlin and Scala, where they are absent; `STANDARD.md` quoted by lobster2 integer bits | lint: each cited path must exist in `git ls-tree BASE`, and each cited section heading must be present. For a parentless export, record the full source revision and export recipe. If either is unknown, record that gap and demonstrate blob identity of each specification, corpus and implementation input used to qualify the oracle |
| C | **Undeclared schemas or fixtures**: the brief relies on a schema or fixture that it neither supplies nor points to | `bench_ints` schema absent; a 110-bit wire with no field declarations; the t12/t13 pilot schemas absent at all twelve secondary BASEs | lint: each schema or fixture named must exist at BASE or be included in the brief; cold read |
| D | **Hidden dependencies on unlanded slots** | example schemas for ranged integers that need other unlanded slots in order to parse | lint: the schemas the gate exercises must use only features landed at BASE plus this slot; reference |
| E | **Not doable inside PATHS** | the Odin table hook returns only an error and Generate never calls it (pin the native slot plus a local emission helper, with no shared-generator integration); the shared generator refuses table fields at BASE, so slot hooks cannot emit; a referee unit wider than PATHS (cook form over every file of `tables/examples/`); the build version tied to the unit; a shared case file chosen by slot alone, so a fix for one language changes the others (cook form, JVM pair) | reference (it gets stuck); referee audit: the referee unit must equal what the PATHS files can produce |
| F | **Rules left undefined** | the default for a range that excludes zero; malformed vs wire_damaged; the shape a refusal is returned in; when a Zig slot replaces the BASE-only refusal sentinel | cold read; reference reports the fact it needed |
| G | **Referee contradicts the pinned spec** | table unbounded lists: SPEC-TABLES at BASE retires `count_over_length` (unfittable elements are `wire_damaged`), but the referee still scored `count_over_length` | referee audit against the spec at BASE; reference that follows the spec goes red |
| H | **Public test can pass without exercising the feature** | a two-chunk byte projection passing ranged integers without any ranged field semantics | cold read; mutation check: the gate must fail when the feature code is stubbed out |
| I | **Environment** | sandbox `TMPDIR`; AppleDouble (`._*`) files in shipped tars (fix: `COPYFILE_DISABLE=1 tar --no-xattrs`); a helper the card needs is missing on the proving machines | red-at-BASE run on a real machine; reference run on a real machine |
| J | **Language mechanics left unstated** | c2 `static inline` helpers; moo2 has no top-level `return`; goose2 namespace append (`import .<tag>;`); js2 name clashes between spliced slot files; java2 package-private access; lua2 slot files spliced into one chunk (slot-prefixed globals); python2 hyphenated file name not importable | notes/<language>.md fed into the body, and a lint check for slot-prefixed names; the reference run surfaces anything left (the missing mechanic shows up as a build failure) |

## Rules

- Every fact comes from the code and spec at BASE. Never type one from memory.
- Any fact a reference needed outside the brief becomes a brief fix at the source (body or
  source file at the card's origin), followed by a regenerate and a new pass from check 1.
- A card with a found gap is withdrawn until it is fixed at its source; nobody works around a gap in the brief.
- Measure models on proven cards first.

## Finite input domains

The constants, enums and flags card has five valid enum ordinals and 32 valid masks.
A public test may enumerate all 160 combinations and derive the expected wire bytes
from the pinned specification. In that domain the referee measures correctness. A
scored input may also occur in an exhaustive public test.

For each language, check the rendered brief and its public examples for any scored
request paired with its expected answer, including answers expressed in prose, tables
or an equivalent byte spelling. In this public set those pairs are published on
purpose (see the README's contamination warning): the check survives as the rule for
any future card whose cases are held back. A published formula for the wire encoding
gives solvers the information they need to calculate the answer themselves.
