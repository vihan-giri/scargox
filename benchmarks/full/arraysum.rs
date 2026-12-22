fn main() {
    let values = vec![1.5f64; 25_000_000];
    let total: f64 = values.iter().sum();
    println!("{}", total);
}
