---
language: gdscript
feature: table unbounded lists
slot: t08-table-unbounded-lists
base: 9c9067e00273ecbff7c62822594b9cd88437d872
schema: https://github.com/mas-bandwidth/schema
revision: 2
canary: sprint-cards-4c2525e9-edba-4f29-abc9-328d6f710508
proven: A card counts as proven when its public gate (DONE-WHEN) and the referee both fail on the unmodified BASE tree, and a genuine implementation written from this brief alone makes both pass. The bodies of proven cards are published unchanged.
cases_sha256: 59eea9ce26f6c496bd5023b49a061ae828c6a22303c5b6df29ad00751263e45d
---
tier: pro
BASE: 9c9067e00273ecbff7c62822594b9cd88437d872
PATHS: internal/codegen/gdscript/slot_t08-table-unbounded-lists.go, internal/codegen/gdscript/runtime/slot_t08-table-unbounded-lists.gd, internal/codegen/gdscript/slot_t08-table-unbounded-lists_test.go
NEEDS: none
TEST: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T08TableUnboundedLists(|NegativeControl)$" ./internal/codegen/gdscript/
DONE-WHEN: env GODOT=$GODOT go test -tags schema_leg_gdscript -v -count=1 -run "^TestSlot_GDScript_T08TableUnboundedLists(|NegativeControl)$" ./internal/codegen/gdscript/
TAGS: lang=gdscript slot=t08-table-unbounded-lists surface=table wave=1 base_sha=9c9067e00273ecbff7c62822594b9cd88437d872

THE REPOSITORY. mas-bandwidth/schema at exact commit 9c9067e00273ecbff7c62822594b9cd88437d872 (trial-clean/gdscript). Read `docs/PORT-GDSCRIPT.md` and `docs/PORTING.md` first. Foundation is landed at base. Edit ONLY the pre-wired slot files in PATHS; touch NO shared files.

THE STANDARD. Never skip when the toolchain is present, weaken an assertion, clamp out-of-range values, or widen PATHS. Follow `docs/SPEC-CONFORMANCE.md` and `docs/SPEC-TESTS.md`: corrupt/truncated wire returns `Refused`; out-of-contract caller value returns `InvalidValue`; zero panics, zero network, `t.TempDir()` + `t.Parallel()`.

THE TASK. Implement Form-1 unbounded lists of unsigned 8- and 16-bit elements for variable GDScript tables. Use the pinned BASE's docs/SPEC-TABLES.md §2.9 and §3. The trial unit is:

    package trial
    table Batch {
        items []uint8
        samples []uint16
    }

Both members are GDScript Arrays of integers. Empty lists elide on write and materialize as empty on read. Preserve insertion order, repetitions, field identity, and element width. The table framing, ID table and foundation scalar support already exist. Register the table:list codec in slotT08TableUnboundedLists; carry element kind through the field descriptor. Implement load_field/save_field in the slot runtime. Test the generated NewBatch, SaveBatch and LoadBatch API with headless Godot. The grader loads the declaration with compiler.New().Load, invokes gdscript.Generate, and calls those same methods. For your Go tests, use unitFromDir(t, dir) and Generate as the package's foundation tests do. The BASE's command-line language policy refuses unbounded GDScript arrays before reaching the emitter; the tests exercise the emitter directly.

Count validation. A []T list has no schema-declared element bound. The storage limit is 2147483647 elements. Within each kind-14 field, validate element kind, bounded field length and canonical count, then require exactly count * element_width bytes of element payload before reserving or populating storage. Use division and remainder to avoid overflow. An invalid count or length returns Refused; do not truncate or clamp. Encode misuse returns InvalidValue. The nonnegative caller count budget used in the guard test is a resource limit, separate from the schema. The ordinary reader supplies the storage limit.

Provide static func checked_count(count: int, width: int, available: int, budget: int, reserve: Callable) -> bool in the slot runtime and use it in load_field before allocation. For unsigned element widths 1 or 2 and nonnegative inputs, call reserve exactly once with count only when count fits both limits and the available element payload exactly, including count zero. Return true on that path. On invalid inputs return false without calling reserve. The guard is tested directly with a recording callable (no real allocation) including at the storage boundary. In normal decoding the callable acquires the element buffer. Materialize integer elements only after successful validation.

PUBLIC TESTS. Keep both prewired test names. Exercise the compiled generator and headless Godot with an empty and nonempty list, repeated members and a width-16 value above 255. Require semantic decode and byte-identical re-encode. NegativeControl must observe both a refused damaged count and zero calls to the recording allocator for an invalid count. Use independent expected bytes or the BASE's trusted Form-1 encoder for the input; never derive both sides from the code under test.

PUBLIC TEXT. Describe the technical change only; never name people, hosts, or internal tools. Open no PR; never rebase or force-push.

REPORT. Red line at base, full `DONE-WHEN` output + exit code at head, and `git diff --stat`.
