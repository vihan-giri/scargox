fn main(){ let mut s=String::from("x"); for _ in 0..27 { let t=s.clone(); s.push_str(&t); } println!("{}",s.len()); }
