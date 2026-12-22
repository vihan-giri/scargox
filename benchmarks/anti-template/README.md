# Anti-template proof — purpose-built 2-line websites

Order (Vihan, 2026-12-20 21:53 IST): the 2-line website generator
must not be one fixed readymade template with name/tagline swapped.
1–2 lines must literally build a complete, good, purpose-built site.

## What replaced the template

`website(name, tagline)` now infers the purpose from name+tagline
(restaurant, clinic, gym, salon, shop, portfolio, software, school,
real estate, hotel, generic) and composes, per purpose and a
deterministic seed from the inputs: palette (3 variants per
purpose), typography, hero style (left / centre / split-panel),
home section order (4 patterns), corner radius, pages, offerings,
testimonials, FAQ, stats, gallery and booking/pricing forms.
Same input = same site; different purpose or name = visibly
different site. Design knowledge lives inside Cargox — this is
composition generated per purpose, not template-free magic.

Custom override remains: `feature(...)` replaces generated
offerings, `theme(...)` replaces the palette, `page(...)` replaces
any generated page, full custom code stays open.

Also fixed while inspecting screenshots: the theme wrap emitted
`<style` without `>` (off-by-one length), so base CSS never applied
in a browser. Fixed in the C runtime; native runtime was unaffected.

## The 7 generated sites (each exactly 2 lines)

| Site | Purpose inferred | Pages | Look |
|---|---|---|---|
| Spice Route | restaurant | /menu /book /story | dark brown, serif, split hero, menu rows with prices |
| CarePoint Clinic | clinic | /services /book | light teal, split hero, stats band, service cards |
| IronPulse Gym | gym | /plans /trial | black/orange, centred hero, gallery first |
| Glow Studio Salon | salon | /services /book | blush light, serif, split hero |
| Urban Thread | shop | /shop /collections | minimal white/black, centred hero, quotes first |
| BrightPath Academy | school | /courses /admissions | light blue, centred hero, stats first |
| Cargox | software | /features /pricing | near-black green, left hero, greeting+visits |

Screenshots (`*.png`, 1280×1600, headless Chrome) and home HTML
snapshots (`*.html`) are in this folder. Every site was run and
checked: home, primary, secondary, about, contact, thanks with
name, docs, `/api`, `/api/info` (returns the inferred `purpose`),
`/api/features`, `/api/status` all 200; unknown path 404.

## Numbers

- Binary per site: 114,944 bytes (all composition data included).
- Build: ~16 ms cached rebuild measured for one site.
- Load: 1,491–2,624 req/s through a Python client (client-bound;
  server itself measured 17,214 req/s earlier at ~2 MB RAM).
- Gates after the change: suite 105/105, security 20/20,
  native 119/119, bootstrap stage1/2/3 identical (quiet tree).
- Native runtime: CarePoint Clinic built `--native-only` serves
  all pages/APIs/404 with `CARGOX_NO_OPT=1`. With the LLVM-style
  optimizer ON, native website binaries segfault (even plain
  custom `page()` sites) — optimizer/codegen bug, not website
  runtime; fallback `CARGOX_NO_OPT=1` works.

## Game variants (5 lines, composed per title)

Coin World (forest, arc coins, collect), Desert Dune Coins
(desert, cacti, adobe plaza, zigzag, timed), Midnight Village
(night + stars, round canopies, visit-houses). Native headless
180 frames: 23/28/22 fps under concurrent load (31–33 quieter);
C backend same worlds: 90/105/59 fps. Screenshots:
`coin-world.png`, `desert-dune-coins.png`, `midnight-village.png`
(native) and `*-c.png` (C backend). Same low-poly renderer —
variation is composition/palette/layout/objective, not AAA art.
Spec: `GAME-VARIATION.md`.
