// Reads one array shape out of the emitted declarations of a unit.
const std = @import("std");

const units = struct {
    pub const t07pilot = @import("t07pilot.zig");
    pub const t07shape = @import("t07shape.zig");
};

extern "c" fn printf([*:0]const u8, ...) c_int;

fn shape(comptime Unit: type, table: []const u8, field: []const u8) bool {
    inline for (comptime std.meta.declarations(Unit)) |t| {
        if (std.mem.eql(u8, t.name, table)) {
            const Table = @field(Unit, t.name);
            inline for (comptime std.meta.declarations(Table)) |f| {
                if (std.mem.eql(u8, f.name, field)) {
                    const Field = @field(Table, f.name);
                    const min: u32 = Field.min;
                    const max: u32 = Field.max;
                    const fixed: bool = Field.fixed;
                    const word: [*:0]const u8 = if (fixed) "true" else "false";
                    _ = printf("{\"ok\":true,\"value\":{\"min\":%u,\"max\":%u,\"fixed\":%s}}\n", @as(c_uint, min), @as(c_uint, max), word);
                    return true;
                }
            }
        }
    }
    return false;
}

pub export fn main(argc: c_int, argv: [*][*:0]u8) c_int {
    if (argc != 4) return 2;
    const unit = std.mem.span(argv[1]);
    const table = std.mem.span(argv[2]);
    const field = std.mem.span(argv[3]);
    var found = false;
    inline for (comptime std.meta.declarations(units)) |u| {
        if (std.mem.eql(u8, u.name, unit)) found = shape(@field(units, u.name), table, field);
    }
    if (!found) _ = printf("{\"ok\":false,\"reason\":\"not_an_array\"}\n");
    return 0;
}
