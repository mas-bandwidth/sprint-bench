pub fn main() void {
    @import("slot_p06-strings-bytes.zig").run() catch {
        _ = puts("refuse unimplemented");
    };
}
extern "c" fn puts([*:0]const u8) c_int;
