// Reads one array shape out of the emitted declarations of one unit. The
// build compiles it once per unit, with that unit's emitted file in ../unit.
package main

import "core:fmt"
import "core:os"
import arrays "../unit"

Found :: struct {
	count: int,
	min:   u32,
	max:   u32,
	fixed: bool,
}

look :: proc(table, field: string) -> (f: Found) {
	for s in arrays.array_shapes {
		if s.table == table && s.field == field {
			f.count += 1
			f.min = s.min
			f.max = s.max
			f.fixed = s.fixed
		}
	}
	return
}

main :: proc() {
	if len(os.args) != 3 {
		os.exit(2)
	}
	f := look(os.args[1], os.args[2])
	switch f.count {
	case 0:
		fmt.println(`{"ok":false,"reason":"not_an_array"}`)
	case 1:
		// The braces ride as arguments: Odin's format string reads `{` itself.
		fmt.printf("%s%d%s%d%s%v%s\n", `{"ok":true,"value":{"min":`, f.min, `,"max":`, f.max, `,"fixed":`, f.fixed, `}}`)
	case:
		fmt.println(`{"ok":false,"reason":"duplicate_entry"}`)
	}
}
