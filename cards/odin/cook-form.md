---
language: odin
feature: cook form
slot: f04-cook-form
revision: 2
cases_sha256: 13feb2a56518ae87503c581636a412dee7eaa53b755d3dd9885450b67768ba47
base: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-2a3ccf31-e796-4794-b4f4-a49e729c4dae
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
---
tier: pro
BASE: d636f55229b9fd50b23d5ec573b9b0f99f6a6357
PATHS: internal/codegen/odin/slot_f04-cook-form.go, internal/codegen/odin/runtime/slot_f04-cook-form.odin, internal/codegen/odin/slot_f04-cook-form_test.go
NEEDS: none
TEST: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F04CookForm(|NegativeControl)$" ./internal/codegen/odin/
DONE-WHEN: go test -tags schema_leg_odin -v -count=1 -run "^TestSlot_Odin_F04CookForm(|NegativeControl)$" ./internal/codegen/odin/
TAGS: lang=odin slot=f04-cook-form surface=fixed wave=1 base_sha=d636f55229b9fd50b23d5ec573b9b0f99f6a6357

# Odin cook form for one bounded root

Implement a little-endian, attributed cook for the title of `RootConfig` in `tables/examples/Tables.schema`. The unit is every schema file in `tables/examples`. This card's input domain contains complete values with UTF-8 `version_note`, `weapons: []` and `profiles: []`. Nonempty weapon and profile collections are outside this exercise. Read the header, region and attribution rules in `docs/SPEC-TABLES.md` §§7.1–7.2 and the JSON convention in §16. The checked-in `testdata/conformance/tables/cook-write/root_default.cook` and `root_default-be.cook` are complete little- and big-endian examples. The default JSON lives under `testdata/conformance/tables/json/root_default.json`. Every valid encode input includes all three members.

## Native runtime

Implement the existing `run_f04 :: proc() -> Packet_Error` in the owned runtime file. Each execution reads one JSON line and prints one JSON reply line, returning `.None` after either success or refusal. Requests contain `v: 1`, `slot: "f04-cook-form"`, `params: {"unit":"tabledemo","root":"RootConfig"}`, `op` and `input`. Use the Odin standard library and the supplied packet runtime. The executable runs without the source tree, fixtures or external tools.

- For `op: "cook"`, read `input.value`. Return `{"ok":true,"value":{"bits":N,"bytes":"…"}}` with lowercase hex and the length in bits. A title occupies at most 16 UTF-8 bytes and cannot contain NUL. Refuse an oversized title or one containing NUL with `{"ok":false,"reason":"invalid_value"}`.
- For `op: "decode"`, `input.bytes` is lowercase even-length hex. Return `{"ok":true,"value":{"version_note":"…","weapons":[],"profiles":[]}}` for a valid title-only image. A refusal returns `{"ok":false,"reason":"…"}`.
- Read a complete 64-byte header before any word. A short header is `truncated`. Reversed cook magic is `foreign_order`. Unknown magic or an invalid native order word is `wire_damaged`. An unexpected unit build version is `layout_unknown`. Either reserved word nonzero is `reserved_not_zero`. Bad alignment is `wire_damaged`. If the supplied byte count disagrees with the declared two part lengths, return `truncated`; perform length arithmetic without wrapping. Malformed part layout, attribution, title length, UTF-8, interior NUL, or noncanonical padding is `wire_damaged`.
- Use the unit's real build version, little-endian C ABI layout and root attribution. The title is a bounded UTF-8 byte field; it is followed by zeroed unused storage and a little-endian 32-bit byte count at its aligned companion. All other region bytes are zero for the input domain above. Compute the canonical result for each title.

## Callable generator

The shared `Generate` in this BASE does not dispatch the F04 slot. In the owned Go file export `func EmitF04Cook(u *ir.Unit) (string, error)`. Keep `emitCookForm(u *ir.Unit) error` and delegate it to the same implementation. Both entry points return an error for a unit lacking the required root. On a checked unit with a `RootConfig` table containing a bounded `version_note`, return one compilable Odin file in package `cook_shape`. Export package-level constants `unit_name` (the schema package name as a string), `build_id` (its 64-bit build version), `record_bytes` (the C ABI size of the root record) and `note_offset` (the byte offset of the title in the root). The pinned compiler provides `ir.BuildVersion(u)`, `ir.RecordLayout(u, u.Tables["RootConfig"])` and `FieldByName("version_note")`. The referee compiles and queries your output for the example unit and a separate unit with a different package and root layout. The second unit only exercises this callable emitter.

## Public witnesses

Implement both prewired tests in the third owned file. Show that the default JSON cooks byte-for-byte to the shipped default image and decodes correctly; round-trip a nonempty multibyte title; compile and read the generated metadata. For the negative control, first accept an unchanged image, then flip one reserved byte and require `reserved_not_zero`. Use isolated temporary directories; with Odin installed, run both named tests in DONE-WHEN. Do not change shared code.
