#+feature dynamic-literals
package main
import emitted "../emitted"
import "core:encoding/json"
import "core:fmt"

main :: proc() {
    n := emitted.blob_member_count()
    names := make(json.Array)
    if n >= 0 && n <= 64 {
        for i in 0..<n {
            append(&names, json.Value(emitted.blob_member(i)))
        }
    }
    value := json.Object{"count"=i64(n), "names"=names}
    msg, err := json.marshal(json.Object{"ok"=true, "value"=value})
    if err != nil { return }
    fmt.println(string(msg))
}
