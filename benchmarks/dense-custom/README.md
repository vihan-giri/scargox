# Dense custom code proof

Order (Vihan, 2026-12-20 21:56 IST): custom code must also be
dense — one Cargox line should do the work of 15–20 Python lines,
with full control, not only the generator.

## New/upgraded primitives

Spec mini-language: items separated by `;`, fields by `|`.
Layout, CSS, JS, validation and escaping defaults are built in;
options stay in the spec, so every line is custom and dense.

`cards menu pricing gallery quotes faq stats table chart steps
checklist strip searchbox tabs paginate(spec,per_page) form cta
block brand store` — plus existing `hero section grid statband
page api theme website feature`.

- `form(action, "Name:text, Email:email, Goal:select:A|B,
  Message:textarea")` — labels, HTML5 validation, styling.
- `store(path, file, thanks_html)` — submission appended to a
  local file (tab-separated), thanks page served with `{field}`
  placeholders. Self-hosted storage, no cloud.
- `searchbox`/`tabs`/`paginate` include their JS.
- `brand(name)` — nav/footer/hero brand for custom sites.
- Implemented in the C runtime (`cargox.py` WEB_HELPER),
  `templates.cargox`, Python compiler registrations and the
  self-hosted compiler (`selfhost/codegen.cargox`); stage3 builds
  the proof site. Native-runtime (`--native-only`) mirror of the
  new primitives is NOT done yet — native dispatch lives in
  files another worker is actively changing (optimizer); C
  backend + self-hosted compiler path is proven.

## Proof: fully custom site, no generator

`custom-site.cargox` — FitTrack Pro: home (hero, strip, stats,
program cards, bar chart, testimonials, CTA), plans (pricing
tiers with highlighted middle, comparison table, FAQ), classes
(live search + tabs), join form with validation + storage,
JSON API, nav/footer, dark theme. **9 lines, 2,234 chars.**

`custom-site.py` — equivalent Python (stdlib only, same pages,
content, design, search/tabs JS, form storage, API).
**384 lines, 15,609 chars.** Both run and route-checked
(`/ /plans /classes /join /api/plans` 200, `/nope` 404, form
POST stores `name=Vihan email=...` and serves "Welcome, Vihan!").

Honest ratio: **42x fewer lines, ~7x fewer chars/tokens**
(≈558 vs ≈3,902 approx tokens). Cargox lines are long because
the spec lives in them — that is the point: each page line
replaces 40–80 Python lines of HTML/CSS/JS/handler boilerplate,
and each primitive call replaces 15–20 lines. Screenshot:
`custom-home.png`, `custom-plans.png` (inspected, premium).

## Game / app density

- Game: 5 lines (`make a game called "Coin World"` …) compose a
  full 3D world (biome/layout/objective per title, character,
  HUD, headless render). A Python equivalent needs a game
  engine + hundreds of lines for a lesser 2D result; not
  written out here, so no fake ratio claimed.
- Android app: `examples/android-app.cargox` 15 lines, real
  4.5MB APK, glassmorphism, 3 screens (Kotlin equivalent
  estimated 350–500 lines earlier; estimate, not measured).
