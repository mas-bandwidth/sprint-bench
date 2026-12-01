const std = @import("std");
extern "c" fn getenv([*:0]const u8) [*:0]const u8;
extern "c" fn puts([*:0]const u8) c_int;
fn env(comptime k: [:0]const u8) []const u8 { return std.mem.span(getenv(k)); }
pub fn run() !void {
    const op = env("P06_OP");
    const layout = env("P06_LAYOUT");
    const cap = try std.fmt.parseInt(usize,env("P06_MAX"),10);
    if (cap != 8) return error.Layout;
    const h = env("P06_HEX");
    var buf: [512]u8 = undefined;
    const raw = try std.fmt.hexToBytes(&buf,h);
    const decode = std.mem.eql(u8,op,"decode");
    var p: []const u8 = raw;
    if (decode) {
        if (raw.len == 0) { _ = puts("refuse wire"); return; }
        if ((raw[0] & 15) > cap) { _ = puts("refuse length_out_of_range"); return; }
        if (raw[0] != raw.len-1) { _ = puts("refuse wire"); return; }
        p = raw[1..];
    }
    if (p.len > cap) { _ = puts("refuse length_out_of_range"); return; }
    if (std.mem.eql(u8,layout,"string")) {
        for (p) |b| { if (b == 0) { _ = puts("refuse interior_null"); return; } }
        if (!std.unicode.utf8ValidateSlice(p)) { _ = puts("refuse invalid_utf8"); return; }
    }
    var packet: [9]u8 = undefined;
    packet[0] = @intCast(p.len);
    @memcpy(packet[1..][0..p.len],p);
    var out: [64]u8 = undefined;
    const msg = try std.fmt.bufPrint(&out,"ok {d} {x}\x00",.{8*(p.len+1),if (decode) p else packet[0..p.len+1]});
    _ = puts(out[0..msg.len-1 :0].ptr);
}
