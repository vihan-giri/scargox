fn main() {
    let n = 1_000_000;
    let mut w = vec![0.5f32; n];
    let g = vec![0.001f32; n];
    let mut m = vec![0.0f32; n];
    let mut v = vec![0.0f32; n];
    for i in 0..n {
        m[i] = 0.9 * m[i] + 0.1 * g[i];
        v[i] = 0.999 * v[i] + 0.001 * g[i] * g[i];
        w[i] -= 0.001 * m[i] / (v[i].sqrt() + 1e-8);
    }
    let sum: f32 = w.iter().sum();
    let dot: f32 = w.iter().zip(&g).map(|(a, b)| a * b).sum();
    println!("{} {}", sum, dot);
}
