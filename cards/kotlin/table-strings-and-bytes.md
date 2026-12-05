---
language: kotlin
feature: table strings and bytes
slot: t04-table-strings-bytes
revision: 5
base: 6fdf1beabd6d540e61db226adebfa034dd6805fd
schema: https://github.com/mas-bandwidth/schema
canary: sprint-cards-6fe5ed1b-7383-4288-a3ab-c95d5c56fc53
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: b914061dc2dbbc7a8b09f5fbc0ae023ef380aeca7a4082498766ddfe362c7702
---
tier: pro
BASE: 6fdf1beabd6d540e61db226adebfa034dd6805fd
PATHS: internal/codegen/kotlin/slot_t04-table-strings-bytes.go, internal/codegen/kotlin/runtime/slot_t04-table-strings-bytes.kt, internal/codegen/kotlin/slot_t04-table-strings-bytes_test.go
NEEDS: none
TEST: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/kotlin/
DONE-WHEN: env JAVA_HOME=$JAVA_HOME JUNIT_CONSOLE=$JUNIT_CONSOLE go test -tags schema_leg_kotlin -v -count=1 -run "^TestSlot_Kotlin_T04TableStringsBytes(|NegativeControl)$" ./internal/codegen/kotlin/
TAGS: lang=kotlin slot=t04-table-strings-bytes surface=table wave=1 base_sha=6fdf1beabd6d540e61db226adebfa034dd6805fd

THE REPOSITORY
mas-bandwidth/schema, at exact commit 6fdf1beabd6d540e61db226adebfa034dd6805fd (trial-clean/kotlin). The tagged compiler already calls emitT04TableStringsBytes with checked ir.Unit. Return uniquely named emitted sources and include nativeT04TableStringsBytes when used. Claim Complete only for a fully implemented declaration. For a field-level operation, exercise the emitted helper independently. Use the shipped wire runtime and the JDK. No sibling slot is required or available.

THE STANDARD
Use the Form-1 variable table rules in docs/SPEC-TABLES.md §§2–5, §16.2 and §22. Read the three-field declaration in tables/t04pilot/Note.schema. Its table fields, lengths, default sequence value and sequence bounds define the unit for this card. The Kotlin driver and tests must run offline using the tools named below.

THE TASK
Emit bounded inline text and opaque-byte payloads including their lengths. Preserve a valid escaped-text value and byte-exact opaque data.
The generator is also run against an independently compiled Note declaration with reordered fields, narrower text and byte bounds, and a different integer kind, range and default. Derive field order, kinds, bounds and elided values from the checked declaration. Both declarations use the same package, root, field names and trial entry point. The request carries the values to encode or the bytes to decode. It carries no schema description.

In the public native test, construct an independent Form-1 Note frame from the documented field kinds, field-name IDs and trailer. Choose valid nonempty text containing a quotation mark, a backslash and a multibyte character, and a payload containing arbitrary octets. Assert the decoded Note fields, canonical re-encoding, and default-field elision. Compute the test bytes independently of the submitted encoder. The previous-form ProfileConfig file and the skipped-field message fixtures in this checkout exercise different transports.

Construct otherwise well-formed Note frames with an ill-formed UTF-8 sequence or an embedded zero in the title. Assert the documented Form-1 damage class. Exercise the same octets in the opaque payload with a valid title and require a successful byte-for-byte round trip. For the negative control, detect a decoder that accepts the malformed title.
Replace both failing witnesses in the owned Go test file. Call runSlotNative with emitted sources (include the foundation runtime) and a suite named sprint.SlotSuite. Run Kotlin 2.4.21, kotlin-test and JUnit Console on JDK 21. Assert actual behavior on both accepted and refused input. Read fixtures from the repo, keeping expected bytes separate from the implementation. Returning a fixture unchanged cannot establish a round-trip.

TRIAL DRIVER CONTRACT (PUBLIC FORM-1 TABLE TRANSPORT).
- Read `test/conformance/kotlin/TRIAL.md`, `test/conformance/kotlin/trial-driver`, `docs/FIXED-FORM-ALGORITHM.md`, and `docs/SPEC-TABLES.md` §§2–4, §16, §22.
- The trial harness compiles `./cmd/schema` (`-tags schema_leg_kotlin`), runs `schema generate --lang kotlin --out emitted unit` on the target Form-1 schema unit (`params`: `{"unit":"t04pilot","root":"Note"}` from `tables/t04pilot/Note.schema`), compiles `emitted/*.kt` into `trial.jar`, and invokes `trial.T04TableStringsBytes` with one UTF-8 JSON request line on stdin, expecting one JSON response line on stdout. For each table this slot fully handles, append its original `*ir.Struct` pointer from `ir.File.Tables` to `feature.Output.Complete` (a `[]ir.Decl`). The generator checks completion using that same pointer.
- On `decode`, `input` is `{"bytes":"<lowercase hex>"}`; validate the Form-1 frame, directory, walk invariants, and trailer (SPEC-TABLES §§2–4) and emit `{"ok":true,"value":<SPEC-TABLES §16 canonical JSON object>}` (no `bits` field on table decode; `title` is a JSON string, `payload` is base64, and `seq` is a JSON number; materialize declared defaults on read).
- On `encode`, `input` is that SPEC-TABLES §16 canonical JSON object; write canonical Form-1 bytes (eliding non-optional fields equal to their §22.2 elision condition) and emit `{"ok":true,"value":{"bytes":"<lowercase hex>","bits":8 * byteLength}}`.
- On refusal, emit `{"ok":false,"reason":"<class>"}` using the SPEC-TABLES §4 class. On Form-1 decode, a kind-12 string containing invalid UTF-8 or a zero byte is damaged wire: return `wire_damaged` in both cases. A kind-14 bytes field accepts arbitrary octets up to its declared byte bound, including the same octets that would make a title invalid. On successful decode, preserve them exactly in base64.

PUBLIC TEXT
Keep committed names and comments about the declared format and its observable behavior. Keep bench paths and sprint correspondence out of generated code.

REPORT
List the three owned paths changed, actual gate exit, positive and refusal case IDs, and discrepancy detected by NegativeControl.
