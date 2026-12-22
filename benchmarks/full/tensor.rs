fn main() {
    let n = 25_000_000usize;
    let mut w = vec![0.01f32; n];
    let g = vec![0.001f32; n];
    let mut m = vec![0.0f32; n];
    let mut v = vec![0.0f32; n];
    for _ in 0..3 {
        for i in 0..n {
            m[i] = 0.9 * m[i] + 0.1 * g[i];
            v[i] = 0.999 * v[i] + 0.001 * g[i] * g[i];
            w[i] -= 0.001 * m[i] / (v[i].sqrt() + 1e-8);
        }
    }
    let total: f64 = w.iter().map(|x| *x as f64).sum();
    println!("{}", total);
}
