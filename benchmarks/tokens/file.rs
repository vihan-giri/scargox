fn main() {
    let t = std::fs::read_to_string("notes.txt").unwrap();
    println!("{} {}", t.split_whitespace().count(), t.len());
    println!("{}", t.trim().to_uppercase());
}
