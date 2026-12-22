# Anti-template game variation — design + C-helper mirroring notes

Order (Vihan, 2026-12-20 21:53 IST): generated output must not be one
fixed readymade template. For the 5-line game the world is now
**composed per title/seed** — biome, palette, tree/house layout,
coin pattern and objective all derive from the game title. Same
title + same counts = same world every time; a different title =
a visibly different world.

Implemented in the native runtime: `selfhost/native_game.cargox`
(`cgxrt_g_title_seed`, `cgxrt_g_biome_for`, `cgxrt_g_palette`,
`cgxrt_g_blob`, composition + placement in `cgxrt_play`, objective
logic in `cgxrt_g_frame`, biome rendering in `cgxrt_g_scene`).
**Not yet mirrored** in the C helper (`GAME_HELPER` in `cargox.py`,
`helper_game` in `selfhost/templates.cargox`) — that is the parent
worker's edit; exact mirroring spec below. Until mirrored, the C
backend still builds the old fixed world for every title.

## Composition spec (mirror this exactly in C)

### Seed
```
h = 2166136261                       // 32-bit FNV-1a offset basis
for each byte b of title:
    h = ((h ^ b) * 16777619) & 4294967295
    // 32-bit on purpose: the native runtime traps multiplication
    // overflow, so a 64-bit FNV multiply crashes there
h ^= ntrees*1000003 ^ ncoins*1000033 ^ nhouses*1000037   // clamped counts
if CARGOX_GAME_SEED set: h ^= atoi(CARGOX_GAME_SEED) & 4294967295
if h == 0: h = 2166136261
repeat 4 times:                      // xorshift64 diffusion to
    h ^= h << 13                     // full width (shifts wrap,
    h ^= (h >> 7) & 144115188075855871   // same ops as cgx_randf)
    h ^= h << 17
if h == 0: h = 12345678912345
cgx_rng_state = h        // existing xorshift64 + cgx_randf unchanged
```
Clamps first (existing): trees/coins ≤ 256, houses ≤ 64, negative → 0.
Note: the old fixed seed `12345678912345` is gone as the RNG state;
it survives only as the h==0 fallback.

### Composition draws (fixed order, always all drawn)
Using `cgx_randf()` in exactly this order, even when a keyword
overrides the biome (so the sequence never shifts):

1. biome roll `(int)(randf*8)`, then keyword override (below)
2. coin pattern `(int)(randf*5)`
3. objective `(int)(randf*3)`; fixups: objective 1 with 0 houses → 0;
   objective != 1 with 0 coins and >0 houses → 1
4. tree layout `(int)(randf*4)`
5. house layout `(int)(randf*4)`
6. palette jitter `(int)(randf*25)-12`
7. shirt index `(int)(randf*6)`
8. pants index `(int)(randf*4)`
9. mountain count `5+(int)(randf*5)`
10. cloud count `3+(int)(randf*4)`, minus 2 for desert/night, min 1
11. phase `randf*2π` (float)
12. mountain height `20+randf*14`
13. cloud height `18+randf*8`
14. tree scale multiplier `0.85+randf*0.5`
15. path width `3+randf*2.5`
16. path slant `(randf-0.5)*14`
17. time limit frames `2700+(int)(randf*1800)` (45–75 s at dt=1/60)
18. strip side: `randf<0.5 ? -1 : 1`
19. 4 tree-cluster centers: `(randf-0.5)*76` x and z each (8 draws,
    drawn for every layout)

### Biome keywords (lowercase title, substring, this priority)
0 forest, 1 desert, 2 snow, 3 beach, 4 night, 5 volcano,
6 autumn, 7 sakura. Check in order: volcano/lava → 5;
snow/winter/frozen/iceberg → 2; desert/dune/cactus → 1;
beach/ocean/island/palm → 3; night/moon/midnight → 4;
autumn → 6; sakura/blossom/candy → 7; forest/jungle/meadow → 0;
otherwise the seed roll. (Short words like "sea"/"ice"/"fall" are
deliberately not keywords — substring false positives.)

### Palette per biome
Full RGB table is in `cgxrt_g_palette` in native_game.cargox —
copy it verbatim: sky top/bottom, fog, ground checker a/b, path,
trunk, leaf1, leaf2, wall, roof, window, mountain, peak +
peak_mode (0 none, 1 snow cap, 2 lava cap), cloud, coin, strip
color (0 = none; beach water / snow frozen lake / volcano lava).
Jitter shifts leaf1/leaf2 by `jitter` and ground a/b by `jitter/2`
(all channels, clamped). Shirt list: (232,84,60) (52,120,220)
(40,180,120) (245,180,40) (150,90,220) (240,240,240). Pants list:
(46,64,120) (60,60,70) (110,80,55) (40,110,100).

C-side changes this implies:
- fog color in `cgx_raster_band` is no longer hardcoded
  (168,205,235); use the palette fog.
- sky gradient interpolates palette sky_top → sky_bot per row.
- ground/path/tree/house/coin/character colors from palette.
  Character shadow = ground_a shaded by -24. House door =
  roof shaded by -30 (after per-house shade).
- strip quad at y=0.015, x from 20..56 or -56..-20 (strip side),
  z -56..56, drawn before the path. Path quad half-width
  path_w/2, endpoints slanted by ∓path_dx at z=-56 / ±path_dx at
  z=+56.
- mountains: count/spacing `140/(count-1)`, x = -70+i*spacing +
  sin(phase+i*2.7)*5, height = mountain_h*(0.75+0.45*|sin(phase*3
  + i*1.93)|), z=78, radius 17, 7 sides; peak cone (r 5.5, h 7)
  at y=height-7 only if peak_mode > 0.
- clouds: x = -55 + i*(110/count) + sin(frame*0.004+phase+i)*2,
  y = cloud_y + (i%3)*3, z = 45+(i%2)*22, rx = 4.5+|sin(phase+
  i*1.7)|*2.5, ry 1.5, rz 2.6.
- night (biome 4): 110 seeded stars as 2px dots plotted on the
  sky fill before rasterizing (geometry occludes them),
  sx=(i*197+(int)(phase*100))%W, sy=(i*89)%(H/2).

### Tree shapes (biome + per-tree kind 0/1/2)
- desert: cactus (green trunk box + 2 arms, leaf1/leaf2).
- beach: palm (3 leaning trunk segments, lean=(kind-1)*0.4,
  6 frond boxes yawed around the top + small blob).
- volcano: dead tree (dark trunk + 3 branch boxes).
- else kind 0 pine (2 cones, leaf1/leaf2 — snow leaf2 is white,
  so snow pines get white tops), kind 1 round (blob canopy
  4 rings×8 sides + smaller blob), kind 2 tall slim (2 narrow
  cones). Blob = `cgxrt_g_blob`, a low-ring `cgx_ball`.

### Placement (draw order matters)
Trees, per tree: draws rx, rz, then layout extras, then scale
`(0.8+randf*0.7)*tree_scale`, then kind `(int)(randf*3)`.
- 0 scattered: x=(rx-0.5)*110, z=(rz-0.5)*110
- 1 clustered: center = clusters[i%4];
  x=cx+(rx+randf-1)*15, z=cz+(rz+randf-1)*15 (2 extra draws)
- 2 avenues: side = i odd ? -1 : 1;
  x=side*(7+(i%3)*7+rx*3), z=-50+100*(i+rz*0.7)/ntrees
- 3 ring: ang=i*2.399963+rx*0.35, rad=14+rz*36,
  x=sin(ang)*rad, z=cos(ang)*rad
- then clamp ±54, spawn clear (|x|<4 && |z|<8 → x+=8),
  path clear (|x|<3.5 → x+=4 or x-=4 by sign)

Coins: 4 parameter draws first — phase=randf*2π,
ccx=(randf-0.5)*24, ccz=22+randf*12, camp=7+randf*7.
step = ncoins>1 ? min(5, 46/(ncoins-1)) : 5; frac = i/(ncoins-1).
- 0 trail: z=6+i*step, x=ccx+(frac-0.5)*camp*1.6+sin(i*0.9+phase)*2.5
- 1 arc: ang=(frac-0.5)*2.4, rad=13+camp,
  x=ccx+sin(ang)*rad, z=ccz+cos(ang)*rad*0.72-8
- 2 spiral: ang=phase+i*0.85, rad=3+frac*17,
  x=ccx+sin(ang)*rad, z=ccz+cos(ang)*rad*0.8
- 3 scattered: x=(randf-0.5)*84, z=5+randf*47 (per-coin draws)
- 4 zigzag: z=6+i*step, x=ccx*0.4 ± camp*(0.75+randf*0.5)
  (sign alternates, per-coin draw)
- clamp x ±52, z 3..52. (Replaces fixed `sinf(i*0.9)*6, 6+i*5`.)

Houses: 2 parameter draws — hcx=(randf-0.5)*36, hcz=20+randf*22;
street_side = hcx<0 ? -1 : 1. Per house: draws r1, r2, (scattered
only: extra yaw draw), scale `0.85+randf*0.45`,
shade `(int)(randf*31)-15`.
- 0 street: side alternates from street_side,
  x=side*(14+r1*8), z=10+frac*38+r2*4, yaw=side*π/2
- 1 village: ang=i*2π/nhouses+(r1-0.5)*0.5, rad=10+r2*5,
  x=hcx+sin(ang)*rad, z=hcz+cos(ang)*rad, yaw=atan2(x-hcx, z-hcz)
- 2 scattered: x=(r1-0.5)*88 (push out of |x|<9 by ±10),
  z=8+r2*42, yaw=(randf-0.5)*1.6
- 3 plaza arc: ang=(frac-0.5)*1.9+(r1-0.5)*0.2, rad=26+r2*9,
  x=sin(ang)*rad, z=cos(ang)*rad, yaw=atan2(x, z)
- clamp x ±50, z 4..52. House rendering: wall/roof shaded by
  shade / shade/2, box yaw=hyaw, door/windows on local -z face
  rotated by hyaw with the box corner rotation
  (wx=hx+(lx*cos+lz*sin)*hs, wz=hz+(-lx*sin+lz*cos)*hs),
  all sizes × house scale. (Replaces fixed ±16 / 12+i*16, yaw 0.)

### Objectives (score/FPS line format unchanged)
- 0 collect: HUD goal line `COLLECT ALL COINS`
- 1 visit houses: HUD `VISIT ALL HOUSES v/n`; a house counts as
  visited within dist² < 30 of its center (tracked always);
  visited houses get a coin-color ball marker above the roof;
  headless autopilot steers to nearest unvisited house first,
  then coins.
- 2 timed: HUD `BEAT THE CLOCK m:ss` (remaining), game ends when
  frame reaches the time limit.
- Goal line drawn under SCORE at (17,41) scale 2, white with the
  same dark shadow offset as SCORE.
- One extra stdout line max, before the unchanged final line:
  `Goal complete: all coins collected` /
  `Goal complete: all houses visited` /
  `Time up: the clock beat you`.
- Final line unchanged: `Game over: score S/N, F frames in T s
  (FPS fps)` — existing tests (`"score" in stdout`, screenshot
  size) keep passing.

### Honest limits
Still the same low-poly software renderer — variation is
composition/palette/layout/objective, not new art quality.
f32 (C) vs f64 (native) placement bits will differ slightly even
after mirroring, same as before.

## Proof (2026-12-20, native path)

Three 5-line variants in this folder, built `--native-only`,
run headless 180 frames at 960x540, PPM + PNG screenshots here:

| Title | Composition | Result (180 frames) |
|---|---|---|
| Coin World | forest (seed roll), arc coins, collect, scattered trees, street houses | score 0/12, 23 fps |
| Desert Dune Coins | desert (keyword), zigzag coins, timed 1:07, ring cacti, plaza-arc adobe houses | score 2/12, 28 fps |
| Midnight Village | night (keyword, stars), zigzag coins, visit houses 2/5 by frame 180, scattered trees/houses | score 0/12, 22 fps |

- FPS measured while other workers bootstrapped on the same
  1.5-CPU VM (load ~3); same binaries hit 31-33 fps in quieter
  moments, old fixed world 30 fps under similar load. Native
  single-threaded rasterizer, honest low-poly as before.
- Determinism: rerunning Coin World gave a byte-identical PPM
  (md5 9c5bac53db42db7d36dffb8d7f78ec63 both runs).
  `CARGOX_GAME_SEED=42` on 13-game changed the world
  (different PPM md5 and score at 120 frames).
- Game-smoke equivalent on the native path: 13-game.cargox
  `--native-only`, 120 frames, final score line + 1.5 MB PPM.
  Full suite not run (concurrent bootstrap/native_test by the
  optimizer worker).
- Build route used: an isolated compiler copy (current
  selfhost sources + pre-edit native_web.cargox, C-built via
  `./cargox build compiler.cargox`) because at proof time the
  in-tree stage3 native build failed for every runtime-needing
  program (`variable 'home'` from the then-in-progress
  native_web.cargox website composition; website builds failed
  identically, hello/dict worked). Once native_web is fixed and
  stage3 rebuilt, plain
  `selfhost/cargox-stage3 build <game>.cargox --native-only`
  is the route; no game-side change needed.
- Overflow lesson baked into the seed: a 64-bit FNV multiply
  traps in the native runtime ("Number became too big"), hence
  the 32-bit hash + xorshift diffusion above.
