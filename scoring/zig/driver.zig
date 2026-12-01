const std = @import("std");
const slotmod = @import("slot_p03-ranged-int.zig");
const Req = struct { v: u8, slot: []const u8, op: []const u8, params: struct { min: []const u8, max: []const u8 }, input: struct { bytes: ?[]const u8 = null, integer: ?[]const u8 = null } };
fn hexval(c: u8) !u8 { return switch (c) { '0'...'9' => c - '0', 'a'...'f' => c - 'a' + 10, 'A'...'F' => c - 'A' + 10, else => error.BadHex }; }
var threaded_io: ?std.Io = null;
fn io() std.Io { if (threaded_io == null) { var th = std.Io.Threaded.init(std.heap.page_allocator, .{}); threaded_io = th.io(); } return threaded_io.?; }
fn out(s: []const u8) !void { try std.Io.File.stdout().writeStreamingAll(io(), s); }
fn printOut(comptime fmt: []const u8, args: anytype) !void {
    var tmp: [512]u8 = undefined;
    const s = try std.fmt.bufPrint(&tmp, fmt, args);
    try out(s);
}
pub fn main() !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    const a = arena.allocator();
    var buf: [65536]u8 = undefined;
    var total: usize = 0;
    while (total < buf.len) { const n = std.Io.File.stdin().readStreaming(io(), &.{buf[total..]}) catch break; if (n == 0) break; total += n; }
    const line = std.mem.trim(u8, buf[0..total], " \r\n");
    const req = try std.json.parseFromSliceLeaky(Req, a, line, .{});
    const min = try std.fmt.parseInt(i128, req.params.min, 10);
    const max = try std.fmt.parseInt(i128, req.params.max, 10);
    if (std.mem.eql(u8, req.op, "decode")) {
        const hex = req.input.bytes orelse "";
        if (hex.len % 2 != 0) { try out("{\"ok\":false,\"reason\":\"wire\"}\n"); return; }
        const raw = try a.alloc(u8, hex.len / 2);
        for (raw, 0..) |*b, i| { b.* = (try hexval(hex[2 * i]) << 4) | try hexval(hex[2 * i + 1]); }
        const r = slotmod.decode(min, max, raw) catch { try out("{\"ok\":false,\"reason\":\"wire\"}\n"); return; };
        try printOut("{{\"ok\":true,\"value\":{{\"integer\":\"{d}\",\"bits\":{d}}}}}\n", .{ r.integer, r.bits });
    } else {
        const val = try std.fmt.parseInt(i128, req.input.integer orelse "0", 10);
        var outb: [64]u8 = undefined;
        const r = slotmod.encode(min, max, val, &outb) catch { try out("{\"ok\":false,\"reason\":\"range\"}\n"); return; };
        try out("{\"ok\":true,\"value\":{\"bytes\":\"");
        for (outb[0..r.len]) |b| try printOut("{x:0>2}", .{b});
        try printOut("\",\"bits\":{d}}}}}\n", .{r.bits});
    }
}
