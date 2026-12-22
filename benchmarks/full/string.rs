fn main() {
    let mut text = String::from("0123456789abcdef");
    for _ in 0..23 {
        text = format!("{}{}", text, text);
    }
    println!("{}", text.len());
}
