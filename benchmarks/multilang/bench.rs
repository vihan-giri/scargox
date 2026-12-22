fn fib(n: i64) -> i64 {
    if n < 2 {
        return n;
    }
    fib(n - 1) + fib(n - 2)
}

fn main() {
    println!("{}", fib(38));
    let mut x: i64 = 88172645463325252;
    let mut acc: i64 = 0;
    for _i in 0..300_000_000i64 {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        acc += x & 1023;
    }
    println!("{}", acc);
    println!("{}", x);
}
