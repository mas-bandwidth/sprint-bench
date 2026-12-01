package main
import rt "../runtime"
import "core:fmt"
main :: proc() {
    if rt.run_p06() != .None { fmt.println("refuse unimplemented") }
}
