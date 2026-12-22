fn main() {
    let mut text = String::from("0123456789abcdef");
    for _ in 0..20 {
        text = format!("{}{}", text, text);
    }
    std::fs::write("/tmp/rust-bench-file.txt", &text).unwrap();
    let back = std::fs::read_to_string("/tmp/rust-bench-file.txt").unwrap();
    println!("{}", back.len());
}
