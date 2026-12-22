fn main() {
    let total: i64 = std::env::args().skip(1)
        .map(|a| a.parse::<i64>().unwrap()).sum();
    println!("{}", total);
}
