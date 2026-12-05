---
language: gdscript
library: reliable
unit: packet-header
slot: port-reliable-packet-header
base: b09c93a6528e95ba00a74f8923cf3a0ea4bd4e60
base_repo: mas-bandwidth/sprint-card-corpus
base_ref: port-bases/reliable
revision: 1
owned: src/packet_header.gd
base_files_sha256: f2a6490304c28d6a657861fcf9636879f2b4ec19d88131c9e431713863ee5ea8
cases_sha256: 29a82fb237ae9a8f9aa6e52513df9c1e039e04084a602c304a5c627f23625df3
---
tier: pro
BASE: b09c93a6528e95ba00a74f8923cf3a0ea4bd4e60
PATHS: src/packet_header.gd
NEEDS: none
TEST: sh check.sh packet-header vectors/packet-header.vec
DONE-WHEN: sh check.sh packet-header vectors/packet-header.vec
TAGS: lang=gdscript port=reliable unit=packet-header surface=port base_sha=b09c93a6528e95ba00a74f8923cf3a0ea4bd4e60

# reliable port, unit packet-header, in GDScript (Godot 4)

## THE REPOSITORY

The tree at BASE is a GDScript (Godot 4) port of `reliable`, a C library (mas-bandwidth/reliable, BSD 3-Clause) that adds packet acknowledgment, fragmentation and reassembly on top of an unreliable datagram transport. The port is built one unit at a time, and this card is one unit: packet header write and read. It builds on no other unit. Edit only `src/packet_header.gd`.

- `src/packet_header.gd`: the file you write. At BASE every function in it fails.
- `tests/driver.gd`: the driver that turns each vector line into calls on your code. Do not edit it.
- `project.godot`, `tests/run.gd` and `tests/text.gd`: the minimal Godot project (so `res://` is the root of the tree), the vector runner and the drivers' token helpers. Do not edit them.
- `vectors/packet-header.vec`: the public vectors.
- `check.sh`: the gate (`DONE-WHEN`).
- `LICENCE-reliable`: the reference library's licence. Keep the licence header at the top of the file you write.

## THE STANDARD

The operation names below are language-neutral. This port's names, signatures and calling conventions are the ones THE INTERFACE declares (for example `insert_entry` where a language reserves `insert`, or callbacks passed with each call where a language cannot store functions): THE INTERFACE decides names and shapes, THE STANDARD decides behaviour.

Every regular packet starts with a variable-length header of 4 to 9 bytes carrying three values: `sequence` (16 bits), `ack` (16 bits) and `ack_bits` (32 bits). Multi-byte integers are little-endian. Sequence arithmetic is modulo 65536.

**Writing** `write(sequence, ack, ack_bits)` returns the header bytes:

1. A prefix byte. Bit 0 is always 0 (a regular packet). For `j` from 0 to 3, bit `j + 1` is set when byte `j` of `ack_bits` (bits `8j` to `8j + 7`) is not `0xFF`. Let `d = (sequence - ack) mod 65536`; bit 5 is set when `d <= 255`. Bits 6 and 7 are 0.
2. `sequence` as two bytes, low byte first.
3. If `d <= 255`, one byte holding `d`; otherwise `ack` as two bytes, low byte first.
4. For `j` from 0 to 3 in order, byte `j` of `ack_bits`, only when that byte is not `0xFF`.

So a header whose `ack_bits` are all ones and whose `ack` is at most 255 behind `sequence` is 4 bytes; the longest is 9.

**Reading** `read(bytes)` returns `(sequence, ack, ack_bits, consumed)`, where `consumed` is the number of header bytes, or rejects the input. With `n` the input length:

1. If `n < 3`, reject.
2. The prefix is byte 0. If its bit 0 is set, reject (that is a fragment, not a regular packet).
3. `sequence` is bytes 1 and 2, low byte first.
4. If prefix bit 5 is set: reject if `n < 4`; otherwise byte 3 is the difference `d` and `ack = (sequence - d) mod 65536`. If bit 5 is clear: reject if `n < 5`; otherwise `ack` is bytes 3 and 4, low byte first.
5. Count how many of prefix bits 1 to 4 are set. If fewer bytes than that remain after the `ack` field, reject.
6. Start from `ack_bits = 0xFFFFFFFF`. For `j` from 0 to 3, if prefix bit `j + 1` is set, the next byte replaces byte `j` of `ack_bits`.
7. `consumed` is the number of bytes read.

The reader ignores prefix bits 6 and 7, does not look at anything after the header (that is the payload), and accepts a non-canonical header (for example an `ack_bits` byte of `0xFF` sent explicitly): only the fragment unit insists on the canonical form.

## THE INTERFACE

This is `src/packet_header.gd` at BASE. Complete it. Keep every name, signature and type it declares: the driver calls exactly these. You may add private helpers in this file. Each declared function is the operation of THE STANDARD that its name or comment gives, in this language's naming (for example `insert_evict`, `insertEvict` or `InsertEvict`).

```gdscript
# Port of mas-bandwidth/reliable. Copyright (c) 2017 - 2026, Mas Bandwidth LLC.
# BSD 3-Clause licence: see LICENCE-reliable at the root of this tree.
## The regular packet header: prefix byte, sequence, ack and ack_bits.
extends RefCounted

const MAX_BYTES = 9


## The standard's write: the header bytes (4 to 9 of them).
static func write(sequence: int, ack: int, ack_bits: int) -> PackedByteArray:
	push_error("not implemented")
	return PackedByteArray()


## The standard's read: {"sequence": int, "ack": int, "ack_bits": int, "consumed": int}, or null to reject.
static func read(data: PackedByteArray) -> Variant:
	push_error("not implemented")
	return null
```

- No `class_name`: the tree is never imported by the editor, so global class names do not resolve. Scripts load each other with `const Name = preload("res://src/<file>.gd")`, as the file at BASE already does; a script that makes instances of itself in a static function preloads itself the same way.
- GDScript `int` is 64-bit and `float` is 64-bit. Wrap sequence arithmetic with `& 0xFFFF` (the `%` operator keeps the sign of a negative left operand), and keep `ack_bits` within 32 bits with `& 0xFFFFFFFF` (`~` flips all 64 bits). `/` between two ints truncates.
- Byte strings are `PackedByteArray`; `slice(begin, end)` and `duplicate()` copy, and `==` compares contents. In Godot 4.7 a `PackedByteArray` is shared, not copied: assigning one to another variable, passing it to a function, or reading it out of a `Dictionary`, an `Array` or an object's property gives the same array, so `append` or `b[i] = x` through any of them changes what every holder sees (checked on this toolchain). Call `duplicate()` when you need an independent copy, for example before appending to a stored header.
- GDScript has no exceptions: a script error stops the function that raised it and the call returns a default value. The runner counts a line during which any script error or `push_error` happened as a failing line, so errors are never silent. At BASE every function in the file calls `push_error("not implemented")`.
- `check.sh` runs `godot --headless --path . --script res://tests/run.gd -- <unit> <vector file>` from the root of the tree; Godot's own error output goes to `.godot-errors.log`, and the run counts as passed only when its last line is `PASS`.

## PUBLIC VECTORS

`vectors/packet-header.vec` holds one case per line: `REQUEST => REPLY`. Lines starting with `#` are comments. Tokens are separated by single spaces and integers are decimal. The driver splits each request, makes the call shown below and compares its reply with the expected one token by token. Byte strings are lowercase hex; `-` is an empty byte string.

| request | calls | reply |
|---|---|---|
| `write S A B` | `write(S, A, B)` (`B` is the unsigned 32-bit `ack_bits`, decimal) | the header bytes, hex |
| `read HEX` | `read(bytes)` on the bytes `HEX` | `SEQUENCE ACK ACK_BITS CONSUMED`, decimal, or `reject` |

The scorer runs the same driver over a larger private set of vectors in the same format, generated from the reference library: more edge cases and randomized cases. Passing the public vectors does not by itself pass the card; implement the standard above.

## RULES

- Toolchain: Godot 4.7, GDScript only, run headless; no addons, no GDExtension, no C#. Use nothing beyond it.
- The unit uses no real time, sockets, network, threads, files or randomness: the driver supplies every input.
- Never hard-code vector lines or their replies.
- Edit only the file in PATHS.

## PUBLIC TEXT

Describe the technical change only: the unit and the standard it implements. Name no people, hosts or internal tools.

## REPORT

List the file you changed, and the `DONE-WHEN` output and exit status.
