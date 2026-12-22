// Equivalent scene + software renderer in Rust, for FPS comparison with
// Cargox's built-in game engine. Same world (24 trees, 12 coins,
// 5 houses), same headless steering, same incremental edge-function
// rasterizer, same row-band threading. Build:
//   rustc -O -C target-cpu=native -C panic=abort game.rs -o game_rs
// Run: FRAMES=600 W=960 H=540 THREADS=4 ./game_rs
use std::time::Instant;

#[derive(Clone, Copy)]
struct V3 { x: f32, y: f32, z: f32 }
#[derive(Clone, Copy)]
struct Tri { a: V3, b: V3, c: V3, color: u32 }

fn v3(x: f32, y: f32, z: f32) -> V3 { V3 { x, y, z } }
fn rgb(r: i32, g: i32, b: i32) -> u32 {
    let r = r.clamp(0, 255) as u32;
    let g = g.clamp(0, 255) as u32;
    let b = b.clamp(0, 255) as u32;
    (r << 16) | (g << 8) | b
}

struct Scene { tris: Vec<Tri> }
impl Scene {
    fn tri(&mut self, a: V3, b: V3, c: V3, color: u32) {
        let (ux, uy, uz) = (b.x - a.x, b.y - a.y, b.z - a.z);
        let (vx, vy, vz) = (c.x - a.x, c.y - a.y, c.z - a.z);
        let (nx, ny, nz) = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx);
        let len = (nx * nx + ny * ny + nz * nz).sqrt();
        let mut shade = 0.72f32;
        if len > 0.0001 {
            let d = (nx * -0.45 + ny * 0.8 + nz * 0.4) / len;
            shade = 0.62 + 0.45 * d.max(0.0);
            if shade > 1.05 { shade = 1.05; }
        }
        let r = (((color >> 16) & 255) as f32 * shade) as i32;
        let g = (((color >> 8) & 255) as f32 * shade) as i32;
        let bl = ((color & 255) as f32 * shade) as i32;
        self.tris.push(Tri { a, b, c, color: rgb(r, g, bl) });
    }
    fn quad(&mut self, a: V3, b: V3, c: V3, d: V3, col: u32) {
        self.tri(a, b, c, col); self.tri(a, c, d, col);
    }
    fn rot_y(p: V3, yaw: f32) -> V3 {
        let (s, c) = (yaw.sin(), yaw.cos());
        v3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c)
    }
    fn box_(&mut self, cx: f32, cy: f32, cz: f32, sx: f32, sy: f32, sz: f32, yaw: f32, col: u32) {
        let (hx, hy, hz) = (sx / 2.0, sy / 2.0, sz / 2.0);
        let mut p = [v3(0.0, 0.0, 0.0); 8];
        let mut i = 0;
        for yy in 0..2 { for zz in 0..2 { for xx in 0..2 {
            let local = v3(if xx == 1 { hx } else { -hx },
                           if yy == 1 { hy } else { -hy },
                           if zz == 1 { hz } else { -hz });
            let r = Self::rot_y(local, yaw);
            p[i] = v3(cx + r.x, cy + r.y, cz + r.z);
            i += 1;
        }}}
        self.quad(p[4], p[5], p[7], p[6], col);
        self.quad(p[1], p[0], p[2], p[3], col);
        self.quad(p[0], p[1], p[5], p[4], col);
        self.quad(p[3], p[2], p[6], p[7], col);
        self.quad(p[2], p[0], p[4], p[6], col);
        self.quad(p[1], p[3], p[7], p[5], col);
    }
    fn cone(&mut self, cx: f32, cy: f32, cz: f32, radius: f32, height: f32, sides: i32, col: u32) {
        let tip = v3(cx, cy + height, cz);
        for i in 0..sides {
            let a1 = 6.2831853 * i as f32 / sides as f32;
            let a2 = 6.2831853 * (i + 1) as f32 / sides as f32;
            self.tri(v3(cx + radius * a1.cos(), cy, cz + radius * a1.sin()),
                     v3(cx + radius * a2.cos(), cy, cz + radius * a2.sin()), tip, col);
        }
    }
    fn ball(&mut self, cx: f32, cy: f32, cz: f32, rx: f32, ry: f32, rz: f32, col: u32) {
        let (rings, sides) = (6, 10);
        for r in 0..rings {
            let p1 = std::f32::consts::PI * r as f32 / rings as f32;
            let p2 = std::f32::consts::PI * (r + 1) as f32 / rings as f32;
            for i in 0..sides {
                let a1 = 6.2831853 * i as f32 / sides as f32;
                let a2 = 6.2831853 * (i + 1) as f32 / sides as f32;
                let mut q = [v3(0.0, 0.0, 0.0); 4];
                let ph = [p1, p2]; let th = [a1, a2];
                let mut k = 0;
                for u in 0..2 { for w in 0..2 {
                    q[k] = v3(cx + rx * ph[u].sin() * th[w].cos(),
                              cy + ry * ph[u].cos(),
                              cz + rz * ph[u].sin() * th[w].sin());
                    k += 1;
                }}
                self.quad(q[0], q[1], q[3], q[2], col);
            }
        }
    }
    fn limb(&mut self, cx: f32, cy: f32, cz: f32, len: f32, thick: f32, swing: f32, yaw: f32, col: u32) {
        let dy = -swing.cos() * len / 2.0;
        let dz = swing.sin() * len / 2.0;
        let off = Self::rot_y(v3(0.0, dy, dz), yaw);
        self.box_(cx + off.x, cy + off.y, cz + off.z, thick, len, thick, yaw, col);
    }
}

struct Cam { x: f32, y: f32, z: f32, sin: f32, cos: f32, focal: f32, w: i32, h: i32 }
fn project(cam: &Cam, p: V3) -> (f32, f32, f32) {
    let (dx, dy, dz) = (p.x - cam.x, p.y - cam.y, p.z - cam.z);
    let rx = dx * cam.cos + dz * cam.sin;
    let rz = -dx * cam.sin + dz * cam.cos;
    let iz = if rz > 0.1 { 1.0 / rz } else { 0.0 };
    (cam.w as f32 / 2.0 + rx * cam.focal * iz,
     cam.h as f32 / 2.0 + 46.0 - dy * cam.focal * iz, iz)
}

fn raster_band(tris: &[Tri], cam: &Cam, fb: &mut [u32], zb: &mut [f32], y0: i32) {
    let (gw, gh) = (cam.w, cam.h);
    let band_y1 = y0 + (fb.len() as i32 / gw) - 1;
    for t in tris {
        let pts = [t.a, t.b, t.c];
        let mut x = [0f32; 3]; let mut y = [0f32; 3]; let mut iz = [0f32; 3];
        let mut behind = false;
        for i in 0..3 {
            let (sx, sy, siz) = project(cam, pts[i]);
            x[i] = sx; y[i] = sy; iz[i] = siz;
            if siz == 0.0 { behind = true; }
        }
        if behind { continue; }
        let area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]);
        if area == 0.0 { continue; }
        let inv_area = 1.0 / area;
        let mut minx = x[0].min(x[1].min(x[2])) as i32;
        let mut maxx = x[0].max(x[1].max(x[2])) as i32;
        let mut miny = y[0].min(y[1].min(y[2])) as i32;
        let mut maxy = y[0].max(y[1].max(y[2])) as i32;
        if maxx < 0 || maxy < y0 || minx >= gw || miny > band_y1 { continue; }
        minx = minx.max(0); miny = miny.max(y0);
        maxx = maxx.min(gw - 1); maxy = maxy.min(band_y1);
        let dw0dx = (y[1] - y[2]) * inv_area;
        let dw1dx = (y[2] - y[0]) * inv_area;
        let dw2dx = -dw0dx - dw1dx;
        let ddepth_dx = dw0dx * iz[0] + dw1dx * iz[1] + dw2dx * iz[2];
        let (cr, cg, cb) = (((t.color >> 16) & 255) as i32,
                            ((t.color >> 8) & 255) as i32,
                            (t.color & 255) as i32);
        for py in miny..=maxy {
            let mut w0 = ((x[1] - minx as f32) * (y[2] - py as f32)
                        - (x[2] - minx as f32) * (y[1] - py as f32)) * inv_area;
            let mut w1 = ((x[2] - minx as f32) * (y[0] - py as f32)
                        - (x[0] - minx as f32) * (y[2] - py as f32)) * inv_area;
            let mut w2 = 1.0 - w0 - w1;
            let mut depth = w0 * iz[0] + w1 * iz[1] + w2 * iz[2];
            let row = ((py - y0) * gw) as usize;
            for px in minx..=maxx {
                let idx = row + px as usize;
                // SAFETY: px/py are clamped to the band before the loop.
                if w0 >= 0.0 && w1 >= 0.0 && w2 >= 0.0
                    && depth > unsafe { *zb.get_unchecked(idx) } {
                    unsafe { *zb.get_unchecked_mut(idx) = depth; }
                    let mut fog = if depth > 0.012 { 0.0 } else { (0.012 - depth) * 22.0 };
                    if fog > 0.55 { fog = 0.55; }
                    let r = (cr as f32 + (168 - cr) as f32 * fog) as i32;
                    let g = (cg as f32 + (205 - cg) as f32 * fog) as i32;
                    let b = (cb as f32 + (235 - cb) as f32 * fog) as i32;
                    unsafe { *fb.get_unchecked_mut(idx) =
                        ((r << 16) | (g << 8) | b) as u32; }
                }
                w0 += dw0dx; w1 += dw1dx; w2 += dw2dx;
                depth += ddepth_dx;
            }
        }
        let _ = gh;
    }
}

fn main() {
    let env_i = |k: &str, d: i32| std::env::var(k).ok()
        .and_then(|v| v.parse().ok()).unwrap_or(d);
    let (gw, gh) = (env_i("W", 960), env_i("H", 540));
    let frames = env_i("FRAMES", 600);
    let threads = env_i("THREADS", 4).clamp(1, 16);
    let mut rng: u64 = 12345678912345;
    let mut randf = move || {
        rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17;
        (rng >> 40) as f32 / 16777216.0
    };
    let (ntrees, ncoins, nhouses) = (24, 12, 5);
    let mut tree_x = vec![0f32; ntrees];
    let mut tree_z = vec![0f32; ntrees];
    let mut tree_s = vec![0f32; ntrees];
    for i in 0..ntrees {
        tree_x[i] = (randf() - 0.5) * 110.0;
        tree_z[i] = (randf() - 0.5) * 110.0;
        if tree_x[i].abs() < 4.0 && tree_z[i].abs() < 8.0 { tree_x[i] += 8.0; }
        tree_s[i] = 0.8 + randf() * 0.7;
    }
    let mut coins: Vec<(f32, f32, bool)> = (0..ncoins)
        .map(|i| ((i as f32 * 0.9).sin() * 6.0, 6.0 + i as f32 * 5.0, false)).collect();
    let mut house_x = vec![0f32; nhouses];
    let mut house_z = vec![0f32; nhouses];
    for i in 0..nhouses {
        house_x[i] = (if i % 2 == 1 { -16.0 } else { 16.0 }) + randf() * 6.0;
        house_z[i] = 12.0 + i as f32 * 16.0;
    }
    let (mut px, mut pz, mut py, mut vy, mut yaw, mut walk) =
        (0f32, 0f32, 0f32, 0f32, 0f32, 0f32);
    let mut score = 0;
    let mut fb = vec![0u32; (gw * gh) as usize];
    let mut zb = vec![0f32; (gw * gh) as usize];
    let mut sc = Scene { tris: Vec::with_capacity(8192) };
    let start = Instant::now();
    for frame in 0..frames {
        let dt = 1.0f32 / 60.0;
        // headless steering toward nearest coin (same as Cargox)
        let (mut best, mut tx, mut tz) = (1e9f32, 0f32, pz + 10.0);
        for c in &coins {
            if c.2 { continue; }
            let (dx, dz) = (c.0 - px, c.1 - pz);
            let d = dx * dx + dz * dz;
            if d < best { best = d; tx = c.0; tz = c.1; }
        }
        let want = (tx - px).atan2(tz - pz);
        let mut diff = want - yaw;
        while diff > 3.14159 { diff -= 6.28318; }
        while diff < -3.14159 { diff += 6.28318; }
        yaw += diff * 0.08;
        let jump = frame % 150 == 100;
        let (mx, mz) = (yaw.sin(), yaw.cos());
        px += mx * 7.0 * dt;
        pz += mz * 7.0 * dt;
        walk += dt * 11.0;
        px = px.clamp(-55.0, 55.0);
        pz = pz.clamp(-55.0, 55.0);
        if jump && py <= 0.0 { vy = 7.5; }
        vy -= 22.0 * dt;
        py += vy * dt;
        if py < 0.0 { py = 0.0; vy = 0.0; }
        for c in &mut coins {
            if c.2 { continue; }
            let (dx, dz) = (c.0 - px, c.1 - pz);
            if dx * dx + dz * dz < 1.4 && py < 2.2 { c.2 = true; score += 1; }
        }
        let cam = Cam {
            x: px - yaw.sin() * 9.5, y: 4.1 + py * 0.4,
            z: pz - yaw.cos() * 9.5,
            sin: (-yaw).sin(), cos: (-yaw).cos(),
            focal: 620.0 * gh as f32 / 540.0, w: gw, h: gh,
        };
        for v in zb.iter_mut() { *v = 0.0; }
        for y in 0..gh {
            let t = y as f32 / gh as f32;
            let col = rgb((90.0 + 90.0 * t) as i32, (160.0 + 55.0 * t) as i32,
                          (235.0 - 20.0 * t) as i32);
            for x in 0..gw { fb[(y * gw + x) as usize] = col; }
        }
        sc.tris.clear();
        for gx in -14..14 { for gz in -14..14 {
            let (x0, z0) = (gx as f32 * 4.0, gz as f32 * 4.0);
            let col = if (gx + gz) & 1 == 1 { rgb(86, 168, 74) } else { rgb(98, 182, 82) };
            sc.quad(v3(x0, 0.0, z0), v3(x0 + 4.0, 0.0, z0),
                    v3(x0 + 4.0, 0.0, z0 + 4.0), v3(x0, 0.0, z0 + 4.0), col);
        }}
        sc.quad(v3(-2.0, 0.02, -56.0), v3(2.0, 0.02, -56.0),
                v3(2.0, 0.02, 56.0), v3(-2.0, 0.02, 56.0), rgb(196, 170, 120));
        for i in 0..7 {
            let mx2 = -70.0 + i as f32 * 24.0;
            sc.cone(mx2, 0.0, 78.0, 17.0, 24.0 + (i % 3) as f32 * 6.0, 7, rgb(110, 130, 165));
            sc.cone(mx2, 17.0 + (i % 3) as f32 * 6.0, 78.0, 5.5, 7.0, 7, rgb(245, 248, 255));
        }
        for i in 0..6 {
            let cx = -50.0 + i as f32 * 19.0 + (frame as f32 * 0.004 + i as f32).sin() * 2.0;
            sc.ball(cx, 20.0 + (i % 3) as f32 * 3.0, 45.0 + (i % 2) as f32 * 22.0,
                    5.5, 1.5, 2.6, rgb(255, 255, 255));
        }
        for i in 0..ntrees {
            let s = tree_s[i];
            sc.box_(tree_x[i], 1.1 * s, tree_z[i], 0.45 * s, 2.2 * s, 0.45 * s, 0.0, rgb(120, 82, 50));
            sc.cone(tree_x[i], 1.9 * s, tree_z[i], 1.7 * s, 3.4 * s, 8, rgb(38, 120, 58));
            sc.cone(tree_x[i], 3.4 * s, tree_z[i], 1.2 * s, 2.6 * s, 8, rgb(48, 140, 66));
        }
        for i in 0..nhouses {
            let (hx, hz) = (house_x[i], house_z[i]);
            sc.box_(hx, 2.0, hz, 6.0, 4.0, 5.0, 0.0, rgb(240, 222, 190));
            sc.cone(hx, 4.0, hz, 4.6, 2.6, 4, rgb(178, 74, 58));
            sc.box_(hx, 1.1, hz - 2.55, 1.1, 2.2, 0.15, 0.0, rgb(110, 72, 44));
            sc.box_(hx - 1.8, 2.4, hz - 2.55, 1.1, 1.1, 0.15, 0.0, rgb(150, 205, 240));
            sc.box_(hx + 1.8, 2.4, hz - 2.55, 1.1, 1.1, 0.15, 0.0, rgb(150, 205, 240));
        }
        for (i, c) in coins.iter().enumerate() {
            if c.2 { continue; }
            let bob = 1.15 + (frame as f32 * 0.06 + i as f32).sin() * 0.18;
            let spin = frame as f32 * 0.05 + i as f32;
            let rx = spin.cos().abs() * 0.55 + 0.06;
            sc.ball(c.0, bob, c.1, rx, 0.55, 0.12, rgb(250, 198, 40));
        }
        let swing = walk.sin() * 0.75;
        let bob = walk.sin().abs() * 0.09;
        let base = py + bob;
        let side = Scene::rot_y(v3(1.0, 0.0, 0.0), yaw);
        sc.ball(px, 0.03, pz, 0.55, 0.03, 0.55, rgb(60, 110, 52));
        sc.limb(px + side.x * 0.17, base + 0.95, pz + side.z * 0.17, 0.9, 0.24, swing, yaw, rgb(46, 64, 120));
        sc.limb(px - side.x * 0.17, base + 0.95, pz - side.z * 0.17, 0.9, 0.24, -swing, yaw, rgb(46, 64, 120));
        sc.box_(px, base + 1.38, pz, 0.72, 0.88, 0.42, yaw, rgb(232, 84, 60));
        sc.limb(px + side.x * 0.48, base + 1.78, pz + side.z * 0.48, 0.78, 0.2, -swing, yaw, rgb(232, 84, 60));
        sc.limb(px - side.x * 0.48, base + 1.78, pz - side.z * 0.48, 0.78, 0.2, swing, yaw, rgb(232, 84, 60));
        sc.ball(px, base + 2.18, pz, 0.34, 0.38, 0.34, rgb(244, 194, 150));
        sc.ball(px, base + 2.38, pz, 0.37, 0.24, 0.37, rgb(38, 32, 30));
        let fwd = Scene::rot_y(v3(0.0, 0.0, 1.0), yaw);
        sc.box_(px + fwd.x * 0.34, base + 2.34, pz + fwd.z * 0.34, 0.5, 0.07, 0.34, yaw, rgb(38, 32, 30));

        let rows = gh / threads;
        if threads == 1 {
            raster_band(&sc.tris, &cam, &mut fb, &mut zb, 0);
        } else {
            let chunk = (rows * gw) as usize;
            let mut fb_chunks: Vec<&mut [u32]> = fb.chunks_mut(chunk).collect();
            let mut zb_chunks: Vec<&mut [f32]> = zb.chunks_mut(chunk).collect();
            std::thread::scope(|scope| {
                for (i, (fbc, zbc)) in fb_chunks.iter_mut()
                    .zip(zb_chunks.iter_mut()).enumerate() {
                    let tris = &sc.tris;
                    let cam_ref = &cam;
                    scope.spawn(move || {
                        raster_band(tris, cam_ref, fbc, zbc, i as i32 * rows);
                    });
                }
            });
        }
    }
    let secs = start.elapsed().as_secs_f64();
    if let Ok(shot) = std::env::var("SHOT") {
        let mut out = format!("P6\n{} {}\n255\n", gw, gh).into_bytes();
        for pxv in &fb {
            out.push((pxv >> 16) as u8);
            out.push((pxv >> 8) as u8);
            out.push(*pxv as u8);
        }
        std::fs::write(&shot, out).unwrap();
        println!("Screenshot saved: {}", shot);
    }
    println!("Game over: score {}/{}, {} frames in {:.2} s ({:.0} fps)",
             score, ncoins, frames, secs, frames as f64 / secs);
}
