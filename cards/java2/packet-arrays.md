---
language: java2
feature: packet arrays
slot: p07-packet-arrays
base: 70fdd43492804abd52db2d1023b802ead400d023
schema: https://github.com/mas-bandwidth/schema
revision: 3
canary: sprint-cards-f976df17-18e2-4b78-9873-1807cb11cc4a
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: adc95faa2e8ea6bc7bf7e73a1280b460db0eca8437746987651c0139274ab808
---
tier: pro
BASE: 70fdd43492804abd52db2d1023b802ead400d023
PATHS: internal/codegen/java2/slot_p07-packet-arrays.go, internal/codegen/java2/runtime/slot_p07-packet-arrays.java, internal/codegen/java2/slot_p07-packet-arrays_test.go, compiler/carries_java2_p07-packet-arrays.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/java2/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME go test -tags schema_leg_java2 -v -count=1 -run "^TestSlot_Java2_P07PacketArrays(|NegativeControl)$" ./internal/codegen/java2/
TAGS: lang=java2 slot=p07-packet-arrays surface=packet wave=secondary base_sha=70fdd43492804abd52db2d1023b802ead400d023

# java2-p07-packet-arrays

## THE REPOSITORY

`mas-bandwidth/schema` at the BASE commit above: the schema compiler, its wire library and the conformance corpus. The `java2` target is a Go generator under `internal/codegen/java2` (behind the build tag `schema_leg_java2`) with pre-wired slot stubs. This card fills the `p07-packet-arrays` slot and edits only the files in PATHS; touch no shared file.

## THE STANDARD

The wire for this slot is `docs/SPEC.md` §4.3 (the `uint16` and array rows) and `docs/PACKET-WIRE-ALGORITHM.md` §1.1 (`PUT_BITS`/`GET_BITS`), §2.1 (`bits_required`), §2.4 (the fixed and counted array rows) and §3 (`END`).

The field is an array of bare `uint16`. Two shapes:

- A fixed array `[N]uint16` has no count prefix: exactly N elements, each 16 raw bits, in order. The logical bit count is `16 * N`.
- A counted array `[Min..Max]uint16` carries the element count first: the count code `count - Min` in `bits_required(0, Max - Min)` bits (zero bits when `Min == Max`), then the elements with no intervening alignment. The logical bit count is `bits_required(0, Max - Min) + 16 * count`.

Bits pack LSB-first. A whole packet ends per §3 (`END`): its length is exactly `ceil(bits / 8)` bytes and the final byte's unused high bits must be zero. A read whose count code is above the declared span refuses before reading any element; it never clamps.

## WHAT THIS BASE CAN AND CANNOT DO

`Generate` in `internal/codegen/java2/java2.go` (a shared file, outside PATHS) emits only marker classes and never calls a slot hook, so this card cannot make `schema generate --lang java2` emit an array field. Do not try, and do not edit `java2.go`. The runtime file is what this card delivers.

## THE TASK

- `internal/codegen/java2/runtime/slot_p07-packet-arrays.java`: `package schema;` with a package-private `final class P07` holding the trial method below. The referee compiles it with only its own `Driver.java` (`javac --release 21 -encoding UTF-8 -d classes Driver.java slot_p07-packet-arrays.java`), without the foundation runtime, so the file must use `java.*` only and must not reference `schema.BitReader`, `schema.BitWriter`, `Refused` or any other runtime class. Keep every class in it non-`public` (the file name is not a class name).
- `internal/codegen/java2/slot_p07-packet-arrays.go` registers `registerSlot("p07-packet-arrays", func() error {...})`. Nothing calls a slot hook at this base, so return `nil` from it; keep the `registerSlot` call.
- `compiler/carries_java2_p07-packet-arrays.go`: leave it without a registration. Registering a carry would claim a generated construct this card does not emit.
- `internal/codegen/java2/slot_p07-packet-arrays_test.go`: replace both failing stubs. Add a small helper in this test file following `java2run`'s pattern: in `t.TempDir()`, write the slot file (read from `runtime/slot_p07-packet-arrays.java` in the package directory) and a test main in `package schema` (for example `schema/SlotMain.java`), compile with `javac --release 21 -encoding UTF-8 -d classes ...`, run `java -cp classes schema.SlotMain`, and assert its output in Go. Keep the build and run under a timeout as `java2run` does.

The two tests are `TestSlot_Java2_P07PacketArrays` and `TestSlot_Java2_P07PacketArraysNegativeControl`, both run by `DONE-WHEN`; both must fail at BASE and pass only through this slot's codec. Unit tests use no real time, sockets or network beyond the harness's own process timeout.

## PUBLIC VECTORS

Assert every element, the bit count and the bytes in both directions; a test that only copies bytes proves nothing.

- Fixed: `encode fixed 4 4 1,2,3,4` returns `ok 64 0100020003000400`, and decoding that image returns `ok 64 1,2,3,4`.
- Counted: `encode counted 2 6 1,2` returns `ok 35 0800100000` (the zero count code in 3 bits, then the two elements), and decoding that image returns `ok 35 1,2`.
- An empty counted list at its minimum: `encode counted 2 6 -` is refused (below the minimum), while `encode counted 0 6 -` returns `ok 3 00`.

## REFUSALS AND NEGATIVE CONTROL

`TestSlot_Java2_P07PacketArrays` must also prove these refusals through the same codec:

- a spare count code: `decode counted 2 6 07` refuses as `value_out_of_range` before reading any elements;
- a fixed array with the wrong element count refuses as `invalid_value`: `encode fixed 4 4 1,2`;
- a counted array outside its bounds refuses as `invalid_value`: `encode counted 2 6 1` and seven elements for `counted 2 6`;
- an element outside `uint16` refuses as `invalid_value`: `encode fixed 1 1 65536` and `encode fixed 1 1 -1`;
- a packet shorter than the field refuses as `past_end`, a whole byte longer as `trailing_data`, and nonzero terminal padding as `nonzero_padding`.

`TestSlot_Java2_P07PacketArraysNegativeControl`: take the valid counted packet `0800100000` in memory, set its count code to 7 (byte `07` in place of `08`'s low bits, giving packet `0f00100000`'s count field), and require the read to refuse as `value_out_of_range`, while the unmodified packet read the same way succeeds. Never modify a checked-in fixture.

## REFUSAL NAMES

Every refusal is named by the trial surface's own tokens: `value_out_of_range` (a read count code beyond the declared span), `invalid_value` (a write-side count or element outside its domain), `past_end`, `nonzero_padding` and `trailing_data` (the packet-end rules of §3, in that stream order: the count check, the field read, then the end checks).

## TRIAL DRIVER CONTRACT (PUBLIC RUNTIME CALL SURFACE)

The referee compiles the slot file with its own `Driver.java` under JDK 21 and runs it, one request per process. The tokens arrive as argv and as a matching line on stdin. The slot class exposes one method:

- `static String run(String[] tokens)` on `schema.P07` returns the reply text without its newline. Requests are five tokens: `encode|decode fixed|counted MIN MAX PAYLOAD`. For a fixed array MIN and MAX both equal its length. For `encode`, PAYLOAD is the comma-separated decimal elements, or `-` for an empty list; for `decode`, PAYLOAD is the lowercase hex packet, or `-` for empty input.
- On success `encode` returns `ok BITS HEX` and `decode` returns `ok BITS VALUES` (the comma-separated unsigned decimal elements, or `-` for an empty list). BITS is the logical bit position just after the last element. A refusal returns `refuse <token>` with the tokens above.

Return exactly these reply strings and never raise: an exception, a missing function or any other reply shape is a failed case.

## PUBLIC TEXT

Describe the technical change only: the packet array codec, its refusals and the tests that prove it. Name no people, hosts or internal tools.

## REPORT

List the files in PATHS you changed, the `DONE-WHEN` output and exit status, the refusals proved, and what the negative control detected.
