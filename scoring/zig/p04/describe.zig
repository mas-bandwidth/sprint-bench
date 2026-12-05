// Reads one compressed float's step count and wire width out of the emitted
// declarations of a unit.
const std = @import("std");

const units = struct {
    pub const p04probe = @import("p04probe.zig");
    pub const p04shape = @import("p04shape.zig");
};

extern "c" fn printf([*:0]const u8, ...) c_int;

fn shape(comptime Unit: type, type_name: []const u8, field: []const u8) bool {
    inline for (comptime std.meta.declarations(Unit)) |t| {
        if (std.mem.eql(u8, t, type_name)) {
            const Type = @field(Unit, t);
            inline for (comptime std.meta.declarations(Type)) |f| {
                if (std.mem.eql(u8, f, field)) {
                    const Field = @field(Type, f);
                    const steps: u32 = Field.steps;
                    const bits: u32 = Field.bits;
                    _ = printf("{\"ok\":true,\"value\":{\"steps\":%u,\"bits\":%u}}\n", @as(c_uint, steps), @as(c_uint, bits));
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
    const type_name = std.mem.span(argv[2]);
    const field = std.mem.span(argv[3]);
    var found = false;
    inline for (comptime std.meta.declarations(units)) |u| {
        if (std.mem.eql(u8, u, unit)) found = shape(@field(units, u), type_name, field);
    }
    if (!found) _ = printf("{\"ok\":false,\"reason\":\"not_compressed\"}\n");
    return 0;
}
