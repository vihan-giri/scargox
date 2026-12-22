const std = @import("std");
pub fn main() !void {
    var gpa = std.heap.GeneralPurposeAllocator(.{}){};
    const a = gpa.allocator();
    var s = try a.dupe(u8, "x");
    for (0..27) |_| {
        const ns = try a.alloc(u8, s.len * 2);
        @memcpy(ns[0..s.len], s);
        @memcpy(ns[s.len..], s);
        a.free(s);
        s = ns;
    }
    var buf: [64]u8 = undefined;
    var w = std.fs.File.stdout().writer(&buf);
    try w.interface.print("{d}\n", .{s.len});
    try w.interface.flush();
}
