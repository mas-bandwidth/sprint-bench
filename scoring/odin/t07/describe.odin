// Reads one array shape out of the emitted declarations of a unit.
package main

import "core:fmt"
import "core:os"
import pilot "../t07pilot"
import shape "../t07shape"

Found :: struct {
	count: int,
	min:   u32,
	max:   u32,
	fixed: bool,
}

look :: proc(shapes: []$T, table, field: string) -> (f: Found) {
	for s in shapes {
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
	if len(os.args) != 4 {
		os.exit(2)
	}
	unit, table, field := os.args[1], os.args[2], os.args[3]
	f: Found
	switch unit {
	case "t07pilot":
		f = look(pilot.array_shapes[:], table, field)
	case "t07shape":
		f = look(shape.array_shapes[:], table, field)
	case:
		os.exit(2)
	}
	switch f.count {
	case 0:
		fmt.println(`{"ok":false,"reason":"not_an_array"}`)
	case 1:
		fmt.printf("{\"ok\":true,\"value\":{\"min\":%d,\"max\":%d,\"fixed\":%v}}\n", f.min, f.max, f.fixed)
	case:
		fmt.println(`{"ok":false,"reason":"duplicate_entry"}`)
	}
}
