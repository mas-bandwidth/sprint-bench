const declarations = @import("fields.zig");
extern "c" fn printf([*:0]const u8, ...) c_int;

pub fn main() void {
    const descriptor = @field(declarations, FIELD_TOKEN);
    const kind: [*:0]const u8 = if (descriptor.is_string) "string" else "bytes";
    _ = printf("%s %u\n", kind, @as(c_uint, descriptor.capacity));
}
