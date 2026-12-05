#+feature dynamic-literals
package main
import "core:encoding/json"
import "core:fmt"
import "core:os"
import shape "../shape"

main :: proc() {
    observed := json.Object{"unit"=shape.unit_name}
    if !(len(os.args) == 2 && os.args[1] == "unit") {
        observed["build_id"] = fmt.tprintf("%016x", shape.build_id)
        observed["record_bytes"] = i64(shape.record_bytes)
        observed["note_offset"] = i64(shape.note_offset)
    }
    reply, err := json.marshal(json.Object{"ok"=true, "value"=observed})
    assert(err == nil)
    fmt.println(string(reply))
}
