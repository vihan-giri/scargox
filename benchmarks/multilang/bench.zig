const std = @import("std");
fn fib(n: i64) i64 {
    if (n < 2) return n;
    return fib(n - 1) + fib(n - 2);
}
pub fn main() !void {
    var buf: [256]u8 = undefined;
    var w = std.fs.File.stdout().writer(&buf);
    const out = &w.interface;
    try out.print("{d}\n", .{fib(38)});
    var x: i64 = 88172645463325252;
    var acc: i64 = 0;
    var i: i64 = 0;
    while (i < 300000000) : (i += 1) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        acc += x & 1023;
    }
    try out.print("{d}\n{d}\n", .{ acc, x });
    try out.flush();
}
