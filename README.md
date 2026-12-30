<p align="center">
  <img src="docs/assets/written-in-scargox.svg" alt="Written in Scargox Language" width="100%">
</p>

<p align="center">
  <img src="docs/assets/scargox-logo-v2.svg" alt="Scargox programming language by Vihan Labs logo" width="420">
</p>

<h1 align="center">Scargox</h1>

<p align="center">
  <img src="docs/assets/scargox-ahead.svg" alt="Where Scargox is ahead" width="100%">
</p>

<p align="center">
  <b>Plain English. Very few lines. Fast native binaries. No cloud.</b><br>
  Scargox programming language by Vihan Labs — beginner-easy and general-purpose.<br>
  🌐 Website: <a href="https://vihan-giri.github.io/scargox/">vihan-giri.github.io/scargox</a><br>
  <a href="https://vihan-giri.github.io/scargox/playground.html">Try the playground</a> ·
  <a href="https://vihan-giri.github.io/scargox/get-started.html">Get started</a> ·
  <a href="https://vihan-giri.github.io/scargox/examples.html">Examples</a> ·
  <a href="https://vihan-giri.github.io/scargox/learn.html">Learn in 1 day</a> ·
  <a href="https://vihan-giri.github.io/scargox/use-cases.html">Use cases</a> ·
  <a href="https://vihan-giri.github.io/scargox/compare.html">Honest comparison</a> ·
  <a href="https://vihan-giri.github.io/scargox/faq.html">FAQ</a> ·
  <a href="https://vihan-giri.github.io/scargox/hi.html">हिंदी में Scargox</a>
</p>

<p align="center">
  <a href="LICENSE-MIT"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <a href="LICENSE-APACHE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue.svg"></a>
  <img alt="Self-hosted" src="https://img.shields.io/badge/compiler-self--hosted-green.svg">
  <img alt="No cloud" src="https://img.shields.io/badge/cloud-none%2C%20self--hosted-orange.svg">
  <a href="https://github.com/vihan-giri/scargox/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/vihan-giri/scargox?style=social"></a>
  <a href="https://github.com/vihan-giri/scargox/network/members"><img alt="GitHub forks" src="https://img.shields.io/github/forks/vihan-giri/scargox?style=social"></a>
  <img alt="Written in Scargox" src="https://img.shields.io/badge/written%20in-Scargox%20language-2ee887.svg">
</p>

---

> **Written in Scargox language.** The Scargox compiler, libraries, examples and tools in this repository are written in Scargox itself. GitHub does not recognise the `.scargox` language yet, so its Languages bar cannot name it.

**Scargox** is a programming language designed around one idea: a beginner
should be able to read code like English, write a real program in a handful
of lines, and still get a tiny, fast, native binary at the end.

- **~90% plain English, ~10% symbols.** No mandatory `fn main`, no
  semicolons, no type annotations required.
- **Very few lines for real results:** a full premium website in **2 lines**,
  a 3D game in **5 lines**, a small LLM interface in **3–4 lines**, an
  Android app in **10–15 lines**.
- **Native machine code, directly.** The compiler is written in Scargox
  itself (self-hosted). There is no Python compiler and no C backend in
  this tree — they were deleted on 2026-12-21 after the native compiler
  proved itself.
- **No Scargox cloud, ever.** Your website or app runs on *your* computer or
  phone. Your data stays with you.
- **Honest numbers.** Every benchmark in this README was measured, with the
  method and the losses stated next to the wins. Where Scargox is behind,
  this README says so plainly.

> **Status:** Scargox is young and moving fast. The core language, native
> compiler, website/game/Android/LLM generators, Windows and macOS program
> generation, and 903 standard libraries work and are tested. The ecosystem
> is small compared to Rust or Python — see
> [Honest comparison](#honest-comparison--wins-and-losses) for exactly
> where Scargox wins and where it still loses.

---

## Table of contents

- [Why Scargox](#why-scargox)
- [Scargox in 30 seconds](#scargox-in-30-seconds)
- [Install / build from source](#install--build-from-source)
- [Your first program](#your-first-program)
- [How to use Scargox](#how-to-use-scargox)
  - [Website in 2 lines](#website-in-2-lines)
  - [3D game in 5 lines](#3d-game-in-5-lines)
  - [Android app in 15 lines](#android-app-in-15-lines)
  - [LLM / AI](#llm--ai)
  - [Server / API](#server--api)
  - [Windows and macOS programs](#windows-and-macos-programs)
  - [Playground and voice coding](#playground-and-voice-coding)
- [Language tour](#language-tour)
  - [Plain English mode](#plain-english-mode)
  - [Easy mode](#easy-mode)
  - [Compact mode (for AI agents)](#compact-mode-for-ai-agents)
  - [Typed mode](#typed-mode)
  - [Errors that help instead of scaring](#errors-that-help-instead-of-scaring)
- [Standard libraries (903)](#standard-libraries-903)
- [Benchmarks](#benchmarks)
  - [Startup, binary size, compile time](#startup-binary-size-compile-time)
  - [Runtime speed](#runtime-speed)
  - [Memory (RAM)](#memory-ram)
  - [Server throughput](#server-throughput)
  - [Lines of code](#lines-of-code)
  - [Tokens (for AI agents)](#tokens-for-ai-agents)
  - [Safety tests](#safety-tests)
- [Screenshots](#screenshots)
- [Platform proof](#platform-proof)
- [Honest comparison — wins and losses](#honest-comparison--wins-and-losses)
- [No cloud: self-hosting promise](#no-cloud-self-hosting-promise)
- [How the compiler works](#how-the-compiler-works)
- [Testing](#testing)
- [Roadmap](#roadmap)
- [FAQ](#faq)
- [Contributing](#contributing)
- [Licence](#licence)
- [Credits](#credits)

---

## Why Scargox

Most languages force a choice:

| Choice | What you get | What it costs |
|---|---|---|
| Easy languages (Python) | Friendly syntax | Slow runtime, big deployment, interpreter to ship |
| Fast languages (Rust, C++) | Native speed | Steep learning curve, long code, slow builds |
| Frameworks (Flask, axum, Unity) | Ready-made pieces | Installs, boilerplate, hundreds of lines before anything shows |

Scargox refuses that choice:

1. **Easy first.** Code reads like English sentences. A beginner can learn
   the basics in one day — see [LEARN-IN-1-DAY.md](LEARN-IN-1-DAY.md).
2. **Dense by design.** One manually written Scargox line does the work of
   roughly 10–20 Python lines, because the design knowledge (premium web
   themes, game engine, app UI, tensor ops) is built into the language —
   not because of a readymade one-template generator. Different names and
   purposes compose visibly different results.
3. **Native and tiny.** Programs compile directly to machine code. A hello
   program is about **1.2 KB** and starts in about **0.53 ms** (measured,
   see [Benchmarks](#benchmarks)).
4. **Yours.** No cloud account, no server bill, no data leaving your
   machine. Dual MIT + Apache-2.0 licence, same as Rust.

Scargox was created by **Vihan** (Vihan Labs), who works from a phone and
wanted a language a beginner in India could learn in a day and still build
real websites, games, apps and AI with. The name was chosen on 2026-12-20.

---

## Scargox in 30 seconds

```rust
set name to "Vihan"
set score to 95
print "Hello" and name
if score is greater than 90 then
    print "Excellent"
end
```

A full website:

```rust
website("Spice Route", "Authentic Indian kitchen — book a table, see the menu")
start(8080)
```

A 3D game:

```rust
make a game called "Coin World"
add 24 trees
add 12 coins
add 5 houses
start the game
```

That is the whole program in each case. No imports, no framework install,
no build file.

---

## Install / build from source

Scargox is self-hosted: the compiler is written in Scargox, and this
repository ships a bootstrap seed binary (base64-encoded at
`selfhost/scargox-stage3.b64.part*`, decode it once after cloning) that
can rebuild the compiler from source. No Python, no C compiler and no
external linker are needed for the normal native build.

```sh
git clone https://github.com/vihan-giri/scargox.git
cd scargox

# One-time: decode the bootstrap seed binary
cat selfhost/scargox-stage3.b64.part* | base64 -d > selfhost/scargox-stage3
chmod +x selfhost/scargox-stage3

# Run a program (compile + run, one command)
./scargox run examples/easy/01-hello.scargox

# Build a standalone binary
./scargox build examples/hello.scargox -o hello
./hello
```

Verify the bootstrap (the compiler compiles itself three times and the
result must be byte-identical each generation):

```sh
sh selfhost/bootstrap.sh
```

Useful commands:

```sh
./scargox run program.scargox              # compile + run
./scargox build program.scargox -o program # native binary only
./scargox build program.scargox --timings  # per-phase build timings
./scargox check program.scargox --json     # machine-readable errors
./scargox playground                      # browser editor, http://localhost:8765
./scargox voice "set score to ninety five print score" --run
./scargox pack program.scargox             # compressed bundle program.scargoxz
./scargox libs                            # list the 903 standard libraries
./scargox add math                        # copy a library into your project
```

Builds are cached: if the source did not change, a rebuild returns from
cache almost instantly. Set `SCARGOX_NO_CACHE=1` to disable the cache.

> **Platform note:** Linux x86_64 is full and proven, and the shipped
> bootstrap seed targets it. The Windows x86_64 compiler host is
> proven on real Windows (os-equal run #11, 2026-12-29, 1f0782d:
> windows-latest green end to end). The macOS arm64 compiler host
> is built from the same self-hosted Scargox source, but its proof
> is still pending — the run #11 Mac job never got a runner
> (GitHub macOS arm64 capacity, cancelled queued), so proven
> equality on a real Mac is not claimed yet. Builds are unsigned
> (SmartScreen/Gatekeeper warnings). See
> [Platform proof](#platform-proof) and
> `packaging/PLATFORM-MATRIX.md`.

---

## Your first program

Create `hello.scargox`:

```rust
set name to "friend"
print "Hello" and name
repeat 3 times
    print "Scargox is easy"
end
```

Run it:

```sh
./scargox run hello.scargox
```

Output:

```text
Hello friend
Scargox is easy
Scargox is easy
Scargox is easy
```

Prefer symbols? The same program in easy mode:

```rust
name = "friend"
print("Hello", name)
repeat 3 times { print("Scargox is easy") }
```

Both styles — and the typed style — can be mixed in one file. The full
one-day tutorial is [LEARN-IN-1-DAY.md](LEARN-IN-1-DAY.md), and
`examples/easy/` contains 14 small programs (hello, variables, if, loops,
lists, functions, a small game, files, websites, plain English, 3D game).

---

## How to use Scargox

### Website in 2 lines

Website support is built into the language. No import, no framework:

```rust
website("Scargox", "Code without limits — the beginner-friendly language that makes coding feel natural")
start(8080)
```

This produces a complete premium multi-page site: home, features, about,
contact form with thanks page, API docs, JSON APIs (`/api`, `/api/info`,
`/api/features`, `/api/status`), custom 404, navigation and footer.

**It is not one fixed template.** Scargox infers the purpose from the name
and tagline — restaurant, clinic, gym, salon, shop, portfolio, software,
school, real estate, hotel or generic — and composes the palette,
typography, hero/layout, section order, pages and content for that
purpose. A restaurant gets `/menu` + `/book` (table booking), a clinic
gets `/services` + `/book` (visit booking), a gym gets `/plans` +
`/trial`, software gets `/features` + `/pricing`. Same input gives the
same site (deterministic seed); a different purpose or name gives a
visibly different site. The design knowledge lives inside Scargox — we do
not claim template-free magic with nothing inside.

Seven different industries, each generated from exactly 2 lines:

| Restaurant | Clinic |
|---|---|
| ![Restaurant website generated in 2 lines](docs/assets/website-restaurant.svg) | ![Clinic website generated in 2 lines](docs/assets/website-clinic.svg) |

| Gym | Software |
|---|---|
| ![Gym website generated in 2 lines](docs/assets/website-gym.svg) | ![Software website generated in 2 lines](docs/assets/website-software.svg) |

Plain English works too:

```rust
make a website for "Scargox" with tagline "Code without limits"
start website on port 8080
```

**Customize by composing, not rewriting.** Start from the 2 lines and add
only what is custom, before `start`:

```rust
website("FitTrack Pro", "AI coaching in one app")
feature("Fast", "Plans that adapt every week")   // your feature cards replace the defaults
theme("clean light")                             // change the look
page("/special", "<h1>Special offer</h1>")        // add a page
page("/about", "<h1>Our story</h1>")              // replace a generated page
api("/api/health", '{"ok": true}')                // add an endpoint
start(8080)
```

**Fully custom sites stay dense.** Each line below is one powerful
primitive with a small spec language (items separated by `;`, fields by
`|`). Layout, CSS, JS and validation defaults are built in; control stays
in the spec:

```rust
brand("FitTrack Pro")
theme("modern dark")
page("/", hero("Train smarter", "AI coaching in one app.", "Plans", "/plans") + strip("No joining fee; Free trial") + stats("5k+|members;4.9|rating") + block("Programs", "Pick your path", cards("Strength|Barbells.|₹1,499/mo;Yoga|Daily mobility.|₹999/mo")) + chart("Jan|42;Feb|55;Mar|61") + quotes("Down 9 kg.|Vikram T.") + cta("Free trial", "First week free.", "Join", "/join"))
page("/plans", pricing("Starter|₹999/mo|Gym access,App;Pro|₹1,499/mo|All classes,Coach,Nutrition") + table("Feature|Starter|Pro;Classes|1/week|Unlimited") + faq("Joining fee?|No.;Pause?|Yes, 30 days."))
page("/join", form("/thanks", "Name:text, Email:email, Goal:select:Fitness|Muscle, Message:textarea"))
store("/thanks", "leads.txt", hero("Welcome, {name|friend}!", "Booked.", "Home", "/"))
start(8080)
```

Primitives include `cards menu pricing gallery quotes faq stats table
chart steps checklist strip searchbox tabs paginate form cta block brand
store`, plus `hero section grid statband page api theme`. `form` gives
labels + HTML5 validation + styling; `store` appends the submission to a
local file and shows a thanks page — self-hosted, no cloud. `store` is
POST-only, refuses cross-site browser submissions (403), rate-limits
each visitor IP (20/minute by default) and caps the file at 10 MiB, so a
public form cannot be used to spam or fill the disk; see `SECURITY.md`
for the opt-outs. Likewise `https_get`/`http_get` refuse loopback,
private and cloud-metadata addresses by default (SSRF guard), with an
explicit env allowlist for local/LAN APIs.

![Fully custom website written in 9 Scargox lines](docs/assets/website-custom.svg)

*Proof: the fully custom site above is **9 Scargox lines**; the equivalent
hand-written Python version measured **384 lines**. Scargox lines are longer because the spec
lives in them — both numbers are stated so the ratio is honest.*

Hand-written pages are also simple:

```rust
name = "Vihan"
page("/", "<h1>Hello from Scargox</h1><p>Welcome to " + name + "'s website.</p>")
page("/about", "<h1>About</h1><p>This website is made in Scargox.</p>")
page("/hello", "<h1>Hello, {name|friend}!</h1>")
api("/api", '{"ok": true, "language": "Scargox"}')
not_found("<h1>404 - Page not found</h1>")
start(8080)
```

- `{name|friend}` — takes `?name=Vihan` from the address or a submitted
  form, otherwise "friend". The value is HTML-escaped, so nobody can
  inject a `<script>`.
- `static_files("public")` serves files under `/static/`.
- `{visits}` is a cookie counter; `{cookie_name}` reads a cookie.
- Themes: `theme("modern dark")`, `theme("clean light")`,
  `theme("sunset")` — large typography hero, stat band, feature grid,
  glass cards, sticky nav, hover states, mobile-friendly.

![Two-line website screenshot](docs/assets/website-two-line.svg)

**Honest limits:** the server is HTTP (HTTPS client works; server TLS is
not there yet), and websockets are not implemented yet.

### 3D game in 5 lines

```rust
make a game called "Coin World"
add 24 trees
add 12 coins
add 5 houses
start the game
```

The built-in engine provides a software 3D renderer (z-buffer, flat
shading, fog), a humanoid character with walk animation and jump, trees,
houses, spinning coins, a score HUD, WASD/arrow keys + space, and a
third-person camera. With a display it opens an X11 window; headless it
renders frames and a screenshot
(`SCARGOX_GAME_FRAMES=240 SCARGOX_GAME_SHOT=shot.ppm`).

![Scargox 3D game screenshot](docs/assets/game.svg)

Measured on this machine: **127 FPS** at 960×540 in the simple scene,
versus **107 FPS** for the same scene ported to Rust. That is a simple low-poly scene, not AAA —
art quality comes from models and assets, and no language sculpts better
than Blender. GLTF/OBJ loading, textures, sound and physics are not in
yet; they are on the roadmap.

The same engine also drives code-written 3D animation. This scene is
14 lines of Scargox scene code (engine code counted separately and stated
in the benchmark notes — no hidden template):

![Code-written 3D animation frame](docs/assets/3d-animation.svg)

| Character close-up | Anime-style close-up |
|---|---|
| ![3D character close-up](docs/assets/character-closeup.svg) | ![Anime-style character close-up](docs/assets/anime-closeup.svg) |

*Honest label: polished low-poly / anime-style chibi rendering with cel
shading and outlines — not AAA, not MAPPA-level anime. Hair is
sphere/cone clumps, mountains are smooth cones, shadows are ellipses,
there are no textures yet.*

Same-scene comparison frame (the Rust/C++/Python ports of this scene
rendered pixel-identical frames; line counts: Scargox scene 14, Rust 154,
C++ 134, Python 105):

![Same-scene comparison frame](docs/assets/compare-frame.svg)

### Android app in 15 lines

`examples/android-app.scargox` is a complete app — 3 tabs
(Home/Tasks/Settings), glass cards, task list, form, toggles and a button,
with all data stored on the phone:

```rust
app("Scargox Life", "Your day, beautifully simple")
tab("Home", "Good evening, Vihan")
card("Focus", "Deep work block - 2 hours, phone away")
card("Health", "8,420 steps today - almost at your goal")
card("Money", "Saved Rs 1,250 this week, on this phone only")
tab("Tasks", "Today")
item("Finish the Scargox Android app", "High priority")
item("Call Mummy", "Evening, after dinner")
item("Walk 20 minutes", "Health goal")
tab("Settings", "Make it yours")
form("Your name", "Type your name")
toggle("Dark glass", true)
toggle("Daily reminder", false)
button("Save on this phone", "No cloud. Your data never leaves this phone.")
make_app()
```

```sh
./scargox build examples/android-app.scargox -o scargox-life.apk
```

**Proof:** the pure Scargox APK (no Java shell, NativeActivity driven by
Scargox-generated native code) opens and runs on a real Redmi 9 — Home,
Tasks and Settings tabs verified with screenshots on 2026-12-22.

| Scargox Life app preview |
|---|
| ![Scargox Life app preview](docs/assets/android-app.svg) |

The app has no INTERNET permission requirement for its data: everything
is stored on the phone. Generated APKs request only the permissions
their row kinds need (a plain card/item/toggle/form/button app requests
none; web/fetch/video/map rows add INTERNET). That is the no-cloud
promise in practice.

### LLM / AI

Tensor operations and ML primitives are built in: `matmul`, `attention`,
`softmax`, `relu`, `adam`, embeddings and gradients, all in-place with no
temporary copies.

`examples/llm/tiny-llm.scargox` is a real 2-layer character transformer
(D=32, context 24, 19,164 parameters) trained from scratch with manual
backprop + Adam. No PyTorch, no libraries.

```sh
./scargox run examples/llm/tiny-llm.scargox
```

Measured: 300 training steps + generation in **0.73 seconds**, peak RAM
**11 MB**, loss **3.37 → 0.34**, and the sample text goes from noise to
recognizable sentences in the training language.

A **big LLM is 4 lines** (`examples/llm/big-llm.scargox`):
`model = llm(text, 512, 64, 8, 2)` builds a real 4,256,794-parameter
transformer (width/context/heads/layers are your choice, not a fixed
template), `train(model, 60)` trains it (measured loss 5.13 → 1.31),
and `generate(...)` answers. Init scale, batch size and default
learning rate auto-scale by width, so big models train instead of
diverging to NaN. More data + more steps = better answers; with only
a few Q&A lines the answers stay garbled - that is a data limit, not
a lines limit.

**Honest limits:** hand-written manual backprop
(`tiny-llm.scargox`, 187 lines) is still longer than PyTorch's 58.
And
ChatGPT-scale AI is data + GPU compute + infrastructure — no language
makes that half. This is a tiny-model proof with very low memory, not a
large-model claim. f16/int8 tensors, gradient checkpointing and mmap data
are roadmap items.

For a small LLM interface, the `ai` library gives `make_llm`, `teach`
and `ask_llm` in 3–4 lines.

### Server / API

The same `website`/`page`/`api`/`start` builtins power APIs and servers.
The server is multi-threaded (worker pool, keep-alive, response cache).
Measured locally under heavy load (50 clients): about **17,214
requests/second**, about **2 MB RAM**, p95 latency under 0.26 ms — ahead
of Go (~9,585 req/s, 13 MB) and Node (~8,841 req/s, 83 MB) in the same
local test. That is a local-machine measurement, not real internet
traffic. ```rust
api("/api/status", '{"ok": true, "language": "Scargox"}')
page("/", "<h1>API server</h1><p>Try /api/status</p>")
start(8080)
```

### Windows and macOS programs

Scargox contains its own PE32+ writer (Windows) and Mach-O writer (macOS),
written in Scargox itself — no C compiler, no MinGW, no external linker.

```sh
./scargox build examples/windows-hello.scargox -o hello.exe   # .exe = Windows
./scargox build examples/windows-app.scargox -o app.exe       # Win32 GUI app
./scargox build examples/macos-hello.scargox -o hello --macos
```

- Windows console hello: **1,536-byte EXE**. Windows GUI app (same app
  DSL as Android): **5,120-byte EXE**.
- macOS hello: **4,096 bytes**.
- **Real-machine proof (2026-12-21):** the Windows programs ran on real
  Windows ("Hello from Scargox on Windows! Answer: 42", GUI app opened),
  and after fixing the signature page size and missing Mach-O parts
  inside Scargox, the macOS program ran on a real Mac
  ("Hello from Scargox on macOS!", "Answer: 42", exit code 0). The
  temporary private test repository used for this was deleted afterwards;
  no Scargox source was published and no money was spent.

**Update 2026-12-28:** the Windows/macOS writers now build general
programs and the compiler itself from the same self-hosted source
(Windows x86_64 PE, macOS arm64 Mach-O), not only the old console/app
subset. **Update 2026-12-29:** the Windows x86_64 compiler host is
proven on real Windows (os-equal run #11, 1f0782d: windows-latest
green end to end — version, hello, Score is 95, run, website serve
+ curl). The macOS arm64 host proof is still pending: the run #11
Mac job never got a runner (GitHub macOS arm64 capacity, cancelled
queued), so proven equality on a real Mac is not claimed yet.
Builds are unsigned (SmartScreen/Gatekeeper warnings; verify the
sha256). No Mac GUI yet; Mac web serving is single-threaded.

### Playground and voice coding

```sh
./scargox playground
# open http://localhost:8765
```

A mobile-friendly browser editor with a Run button, examples and a mic
button. When an error occurs, the exact place is underlined, the cursor
jumps to the error line, a solution is shown, and safe fixes can be
applied in one click (for example a did-you-mean rename or a missing
`end`).

Voice coding is deterministic dictation, not AI generation: you speak
your own code words and symbols/quotes are inserted by rule.

```sh
./scargox voice "set score to ninety five print score" --run
```

Numbers spoken as words work ("ninety five", "one lakh"). The playground
mic uses the Web Speech API (Chrome/Edge).

> The playground runs code on your local machine (127.0.0.1 only). It is
> for your own computer — do not expose it as a public server.

---

## Language tour

Scargox has three faces over one compiler. Mix them freely in one file.

### Plain English mode

About 90% English, symbols almost never needed (only quotes around text).
In the example below symbols are 4.2% of the file, and those are just the
quotes:

```rust
set name to "Vihan"
set score to 95
print "Score is" and score
if score is greater than 90 then
    print "Excellent" and name
otherwise
    print "Keep trying" and name
end
repeat 3 times
    print "Scargox is easy"
end
set total to 0
for each number from 1 to 10
    add number to total
end
print "Total is" and total
define double with number
    return number times 2
end
set answer to double with 21
print "Double is" and answer
```

Sentences that work:

| Sentence | Meaning |
|---|---|
| `set score to 95` / `score is 95` | create/change a variable |
| `add 5 to score` / `subtract 5 from score` | add/subtract |
| `multiply score by 2` / `divide score by 2` | multiply/divide |
| `increase lives by 1` / `decrease lives by 1` | increase/decrease |
| `set total to price plus tax` | plus, minus, times, divided by, multiplied by |
| `print "Score is" and score` | print, joined with `and` (`say`/`show` also work) |
| `if score is greater than 90 then ... otherwise ... end` | greater/less than, equal to, not equal to, at least, at most |
| `repeat 3 times ... end` | repeat |
| `for each number from 1 to 10 ... end` | counting loop |
| `for each value in scores ... end` | loop over a list |
| `while lives is greater than 0 ... end` | while loop |
| `set scores to list of 10 and 20 and 30` | make a list |
| `print length of scores` | length of list/text |
| `define double with number ... return number times 2 ... end` | your own function (`give back` also works) |
| `set answer to double with 21` | call a function |
| `ask name "Your name? "` | ask the user |
| `make a page at home with heading "..." and text "..."` | website page |
| `make an api at status with message "ok"` | JSON response |
| `start website on port 8080` | start the website |
| `stop` / `skip` | break / continue a loop |

**Honest note:** this is not free-form English understanding. The fixed
sentences above work; a random English sentence will get a friendly
error with a hint, not magic.

### Easy mode

| Thing | Example |
|---|---|
| Print | `print("Hello", name)` — each print on a new line |
| Variable | `score = 95`, then `score = score + 5` (no let/mut needed) |
| Text + number | `print("Score: " + score)` |
| If | `if marks >= 90 { } elif marks >= 75 { } else { }` |
| And/or/not | `if age >= 18 and age < 60 { }` |
| For loop | `for i in 1 to 10 { }` (both 1 and 10 included) |
| List loop | `for score in scores { print(score) }` |
| Repeat | `repeat 3 times { print("again") }` |
| While | `while lives > 0 { lives = lives - 1 }` |
| List | `scores = [85, 92, 78]`, then `scores[0]`, `len(scores)` |
| Function | `fn add(a, b) { return a + b }` — types optional |
| Short function | `fn square(n) { n * n }` — last line is the answer |
| Input | `name = ask("Your name? ")` / `n = input_int()` |
| Comments | `// comment` or `# comment` |
| Semicolon | optional — write it or not, both work |

Top-level code runs directly; `fn main()` also works (top-level code runs
first, then main). Functions can be written anywhere — above or below
the call.

### Compact mode (for AI agents)

The same compiler accepts a compact style with the fewest tokens, so AI
agents can write correct Scargox cheaply:

```rust
x=95
name="Vihan"
print("Score",x)
if x>90 { print("A") } elif x>50 { print("B") } else { print("C") }
for i in 1 to 10 { print(i) }
scores=[85,92,78]
for s in scores { print(s) }
fn add(a,b) { return a+b }
fn sq(n) { n*n }
```

Rule for agents: **always write the shortest Scargox that does the job.**
Default to the generators/helpers; never hand-write what Scargox already
generates.

### Typed mode

When you want types, they are there:

```rust
fn fib(n: i64) -> i64 {
    if n < 2 {
        return n;
    }
    return fib(n - 1) + fib(n - 2);
}

fn main() {
    let name: str = "Vihan";
    let mut total = 0;
    for i in 0..15 {
        total += fib(i);
    }
    println("Hello,", name);
    println("total:", total);
}
```

| Thing | Example |
|---|---|
| Function with types | `fn add(a: i64, b: i64) -> i64 { return a + b; }` |
| Variable with type | `let x: f64 = 1.5;` (`let`/`let mut` are optional) |
| Types | `i64`, `i32`, `f64`, `f32`, `bool`, `str` |
| Print variants | `println(x)` = `print(x)`; `write(x)` adds no newline |
| For range | `for i in 0..10 { }` (10 excluded), `for i in 1..=10 { }` |
| Break/continue | `break` / `continue` |
| Array | `let a = [10, 20, 30]; println(a[1], len(a));` |
| String join | `let s = "Hello" + ", " + "world";` |
| Constant | `const MAX = 100` (type optional) |
| Cast | `let x = 7 as f64 / 2 as f64;` |
| Operators | `+ - * / % == != < <= > >= && \|\| ! & \| ^ << >>` and `+= -= *= /= %= ^= &= \|= <<= >>=` |
| Numbers | `42`, `1_000_000`, `0xFF`, `0b101`, `3.14`, `1e6` |

Type checking is real: putting text into a number variable gives a clear
error with a line number, not a crash.

**Type-guessing limit (honest):** if a function parameter has no type,
Scargox guesses — from text usage or a literal at the call site, otherwise
whole number (`i64`). Return type is guessed from the `return` line. If a
guess is wrong, write the type explicitly:
`fn greet(who: str) -> str { ... }`.

### Built-in functions (selection)

- **Print/input:** `print(...)`, `println(...)`, `write(...)`,
  `ask("question? ")`, `input()`, `input_line()`, `input_int()`
- **Math:** `sqrt(x)`, `pow(a, b)`, `abs(x)`, `min(a, b)`, `max(a, b)`,
  `floor(x)`, `ceil(x)`, `log(x)`, `exp(x)`, `tanh(x)`
- **String:** `len(s)`, `upper/lower/trim(s)`, `replace(s, a, b)`,
  `count(s, part)`, `count_words(s)`, `str_contains(s, part)`,
  `str_of_int(n)`, `str_of_float(x)`, `parse_int(s)`, `parse_float(s)`,
  `chr(code)`, `env("HOME")`, `exit(0)`
- **Tensors/ML:** `zeros(n)`, `ones(n)`, `fill(n, v)`,
  `zeros32/ones32/fill32`, index `w[i]`, `len(w)`, `push/pop`, `sum(w)`,
  `dot(a, b)`, `matmul`, `matmul_at`, `matmul_bt`, `relu`, `softmax`,
  `adam(w, g, m, v, lr, step)`, `attention`, `embed`, `rand_fill`,
  `zero/add_to/copy_to/scale` — all in-place, no temporary copies.
- **Game:** `game("Title")`, `trees(n)`, `coins(n)`, `houses(n)`,
  `play()`
- **Random/time:** `seed_random(42)`, `random_range(1, 101)` (upper bound
  excluded), `time_ms()`, `sleep_ms(100)`
- **File:** `read(path)`, `save(path, data)`, `read_file(path)`,
  `write_file(path, data)`, `file_exists(path)`
- **Args:** `argc()`, `arg(1)`
- **Website:** `website(name, tagline)`, `theme("modern dark")`,
  `page(path, html)`, `api(path, json)`, `not_found(html)`,
  `static_files("public")`, `start(port)`

### Errors that help instead of scaring

A mistake should never crash your program or print garbage. Scargox errors
underline the exact place, explain in friendly English, and show a
solution:

```text
Oops! I don't know the variable 'scroe' yet
  --> program.scargox:2:7
  2 | print(scroe)
    |       ^^^^^
  Solution: Did you mean 'score'? Check the spelling.
```

Compile-time checks reject definite errors before the program runs
(known out-of-range index, division by a known zero, known overflow,
mutating a list while a loop reads it, and more — 84/84 safety tests
pass). Runtime checks stay ON in release builds too: bounds, overflow,
division by zero and bad shifts produce a friendly error, never garbage
or a silent crash.

> **Borrow/ownership checker (2026-12-22):** Scargox now tracks alias
> groups itself — no new syntax, no lifetime annotations, beginner code
> unchanged. It rejects definite aliasing hazards at compile time:
> size changes through any alias (`w=zeros32(2); b=w; pop(b); print(w[1])`
> is now a compile error), the same handle changed and read in one call
> (builtins and user functions), and use-after-close/double-close of
> connections — each with underline + plain-English solution. Safety
> tests: **84/84** (was 58). Honest limit: still **not** Rust-equal — no
> lifetimes/moves, no thread-safety or formal proof; unknown aliasing is
> forgotten, never guessed. ---

## Standard libraries (903)

Zero-install standard libraries. Import in one line:

```rust
import "math"
print(clamp(150, 0, 100))
```

Or in plain English: `use the math library`.

| Library | Functions | What it does |
|---|---:|---|
| ai | 5 | make_llm, teach, ask_llm... |
| audio | 7 | note_frequency, save_tone, save_melody (WAV)... |
| color | 12 | rgb_to_hex, hex_to_rgb, hsl_to_hex, mix_hex... |
| crypto | 7 | sha256, base64_encode/decode, hex, make_uuid... |
| csv | 5 | csv_field, csv_count, csv_number... |
| data | 18 | stack, queue, set, priority queue... |
| dates | 10 | weekday_name, add_days, days_between... |
| files | 5 | read_text, write_text, file_words... |
| gamekit | 8 | health_bar, level_from_xp, rank_name... |
| geo | 8 | distance_km, bearing_degrees, sin_degrees... |
| http | 4 | fetch (HTTPS), fetch_json_num... |
| image | 7 | solid/gradient/checker PPM, grayscale, invert... |
| json | 5 | json_number, json_get, json_object... |
| math | 10 | clamp, lerp, gcd, factorial, percent, distance... |
| money | 6 | indian_format, rupees, compact_indian, gst_price... |
| patterns | 9 | match_pattern (`* ? [a-z]`), find/replace/count... |
| random | 5 | dice, coin_flip, chance... |
| stats | 10 | numbers_from_text, average, median, sort_numbers... |
| strings | 10 | shout, reverse_text, pad_left, word_at... |
| testing | 3 | expect_eq, expect_true, expect_text |
| text | 9 | slugify, truncate_text, initials, camel_case... |
| time | 5 | now_ms, elapsed_ms, format_seconds... |
| units | 9 | km_to_miles, celsius_to_fahrenheit, bytes_text... |
| urls | 7 | url_encode/decode, query_value, escape_html... |
| validation | 8 | is_email, is_indian_phone, is_url, password_label... |
| web | 5 | site, launch, add_feature... |

**903 libraries, 8733 functions**, each with an example in
`libraries/examples/` and tests in `tests/libraries_test.py`
(114/114 passing). `./scargox libs` lists them; `./scargox add math` copies
one into your project's `scargox_packages/` and records it in
`scargox.toml`; `./scargox add <folder>` and `./scargox add <git-url>`
install local and git packages the same way.

**Honest limits:** `patterns` is a simple pattern language (`*`, `?`,
`[a-z]`, `[!0-9]`, `\` escape), not full regex. `stats`/`data` lists hold
whole numbers. `image` reads/writes PPM (P3) pictures. `audio` writes WAV
at 22050 Hz. `sha256` is real SHA-256 (checked against test vectors) but
is not a password hash.

**Honest count:** Rust has ~150,000 crates and Python ~500,000 packages.
Scargox does not match that count and will not pretend to. The win today
is that the common 80% is built in, tested, and needs zero install. The
library count will grow in tested batches, with community help.

---

## Benchmarks

All numbers below were measured on the development VM (Linux x86_64)
during 2026-12-20 to 2026-12-21, with interleaved rounds and medians
where timing matters. Measured numbers are stated inline below
(`FULL-COMPARISON.md`, `MULTILANG.md`, `RUST-COMPARISON.md`,
`losing-categories-2026-12-21.md`, `TOKENS.md`, `SIZE.md`,
`WEBSITE-LINES.md`, `GAME-LINES.md`, `LLM-LINES.md`). Nothing is
hard-coded to a benchmark, and rivals are never slowed down.

> **Era note (2026-12-29 audit):** the 2026-12-20/21 numbers below are from the old C-backend era (deleted 2026-12-21). On the current native compiler the fib+loop ranking has flipped — Rust 1,174 ms vs Scargox 1,418 ms measured 2026-12-26 (see blood-gap-plus/SPEED-TABLES.md). Rows not yet re-measured on the native compiler are historical, not today's speed.

### Startup, binary size, compile time

Same hello program, interleaved rounds, median of 51, fork/exec included
for everyone, output verified:

| | Startup median | Binary size |
|---|---:|---:|
| **Scargox native** | **0.52–0.54 ms** | **1,240 B** |
| Zig 0.15.1 ReleaseFast | 0.54 ms | 16,376 B |
| C (gcc -O3) | 1.17 ms | 15,960 B |
| Rust 1.100.1 (opt3 + LTO + strip) | 1.47 ms | 289,760 B |
| Go 1.25 | 2.60–2.65 ms | 1,503,416 B |

How: native ELF, no libc, no dynamic loader, dead-runtime elimination,
and a lazy heap arena (mapped on first allocation, not at startup).
Scargox opens about **2.7× faster than Rust** here, level with Zig, in a
1.2 KB binary.

Compile time: native build of hello takes about **6–12 ms**; a no-change
rebuild measured **11.4 ms** versus Rust at about **108 ms** in the same
comparison. Small binaries stay small in pack mode too:
`scargox pack` compressed the tiny-LLM source bundle from 10,469 to
2,566 bytes (25%).

### Runtime speed

| Workload | Scargox | Rust | Others | Verdict |
|---|---:|---:|---|---|
| fib + loop compute | **1,037–1,043 ms** | 1,155–1,170 ms | C 1,067–1,079, C++ 1,054, Go 1,307 | historical (C-backend era); native re-measure 2026-12-26: Scargox ~21% behind Rust on fib(38)+300M |
| Loop, runtime bound (10M) | **5.89 ms** | — | C (gcc -O3) 6.47 ms | **win vs C** |
| Loop, constant bound (10M) | 6.04 ms | — | C **1.06 ms** (GCC closed-forms the sum) | **lose vs C** — no closed-form summation yet |
| String doubling to 128 MB | **0.55 ms** (lazy rope) | 212.8 ms (earlier) | Bun 7.41 ms, Node 87 ms | **win** |
| Tensor Adam (5M×4, 10 steps) | **126–148 ms** | 141 ms (f32) | — | **win/tie** |
| Game scene FPS (960×540) | **127 FPS** | 107 FPS | — | **win** (simple scene, not AAA) |

The string result comes from lazy rope concatenation: above a size
threshold, `s = s + s` links rope nodes instead of copying, and every
consumer materializes safely when it needs flat text. Repeated
concatenation (`s = s + "x"` × 200,000) completes in 0.17 s at 42.5 MB
peak; before the rope it could run out of memory. Honest cost: the rope
runtime is on x86_64 today; ARM64/ARM32/Android/Windows/macOS runtimes
still use the older copying concatenation (correct, slower there).

> **Renderer 4x (2026-12-22, measured):** same scene (32,426 triangles,
> 1920x1080 supersample to 1280x720, Gouraud + specular, z-buffer, fog),
> same quality: frame **248.1 ms -> 61.8 ms = 4.02x faster** single-worker
> (preceding identical run 3.97x; ~4.0x within run-to-run noise, not
> comfortably above). Per-triangle 7.65 -> **1.91 us/tri** vs Rust 6.39 and
> C++ 6.23 on the comparable compare scene — native raster kernels vs
> scalar rasterizers, not language-vs-language. Quality proof: 959 of
> 7,372,800 pixels differ from before, max channel diff 1 (exact-edge
> rounding); no resolution/shading/triangle-count change.

### Memory (RAM)

Method matters: `ru_maxrss` on this VM has an ~11 MB floor (`/bin/true`
measures 11.1 MB), which produced an earlier "11 MB = 11 MB tie" that we
retracted. Real numbers below are `/proc/<pid>/status` VmRSS/VmHWM of
the running program. Rust = rustc 1.100.1 `-O -C lto=fat -C strip=symbols`.

Runtime RSS, same workload both sides:

| Workload | Scargox | Rust | C |
|---|---:|---:|---:|
| hello + sleep | **20 KB** | 2,120 KB | 1,544 KB |
| tensor 4×10M f32 + Adam step | **156,276 KB** | 158,424 KB | — |
| array push 1M i64 | **7,836 KB** | 9,916 KB | — |
| 10k small dicts (3 keys) | **1,436 KB** | 3,716–3,780 KB (best case) | — |

Compiler peak RSS building a program, before → after optimization:

| Build | Before | After | Time before → after |
|---|---:|---:|---|
| 2-line website | 184.6 MB | **38.3 MB** | 1,363 → 204 ms |
| 5-line game | 218.5 MB | **37.9 MB** | 1,353 → 177 ms |
| 3-line LLM | 185.0 MB | **21.9 MB** | 1,275 → 106 ms |
| compiler self-build (~63k lines) | 1,046 MB | **399 MB** | — |

For scale, `rustc -O -C lto=fat` compiling the hello+sleeper program
peaked at 182.5 MB. The compiler self-build peak (~399 MB) is still the
weak spot and is stated, not hidden.

### Server throughput

Local heavy-load test (50 clients, same page, this machine): Scargox
**17,214 requests/second** at about **2 MB RAM**, versus Go ~9,585 req/s
(13 MB) and Node ~8,841 req/s (83 MB). Single-client: Scargox 6,067 req/s
versus Python `http.server` (threading) 2,511 req/s. Flask was not
installed on the measurement machine, so no Flask number is claimed.
Local measurement only — not real internet traffic.

### Lines of code

| Task | Scargox | Comparison |
|---|---:|---|
| Full premium website | **2 lines** | Hand-written in Scargox: 338–453 lines |
| Same website, frameworks | **7 lines** (custom) | Python/Flask 26, Rust/axum 51 |
| Fully custom website | **9 lines** | Equivalent Python 384 lines |
| 3D game | **5 lines** | C++/raylib 87 lines, C#/Unity script 99 lines |
| Android app | **15 lines** | Kotlin ~350–500 (estimate), Flutter ~250–350 (estimate) |
| 3D animation scene | **14 lines** | Rust 154, C++ 134, Python 105 (same scene) |
| Big LLM (4.25M params) | **4 lines** | PyTorch ~58 lines for a tiny model; manual backprop here is 187 |

Few lines must never mean a readymade template or a downgrade: each
dense line is manually written spec that composes a distinct result, and
genuinely large custom projects can use as much code as they need.

### Tokens (for AI agents)

Same 4 tasks, approximate tokens = chars/4:
Scargox compact **~107 tokens**, Python ~186, Rust ~326 — about 43% fewer
than Python and 67% fewer than Rust. Honest notes: Python still wins a
tiny CLI one-liner, and English mode uses ~30–45% more tokens than
compact mode (it is for humans). Errors are token-cheap too:
`./scargox check file.scargox --json`.

### Safety tests

- Borrow checker + definite-error compile-time checks: **84/84** (`tests/safety_test.py`)
- Security attacks (traversal, header injection, oversized/slow
  requests, and more): **53/53** (`tests/security_test.py`)
- Main suite: **107/107** (`tests/run_tests.py`)
- Native tests: **266 passed / 0 failed / 46 skipped**
- Libraries: **1844/1844** (`tests/libraries_test.py`)
- Windows/macOS structure tests: **36/36** (`tests/windows_macos_test.py`)
- OS-equal structure tests: **257/257** (`tests/os_equal_test.py`,
  Linux cross-build + structure; real Windows execution proven in
  os-equal run #11, 2026-12-29, 1f0782d — Mac job got no runner,
  capacity, so Mac execution proof is still pending)
- ARM64 under qemu: **161/161**
- Bootstrap: gen1 = gen2 = gen3 **byte-identical**

---

## Screenshots

Website generated from 2 lines, four industries (restaurant, clinic,
gym, software) — see [Website in 2 lines](#website-in-2-lines) above.
More proof images:

| Custom website (9 lines) | Two-line website |
|---|---|
| ![Custom website](docs/assets/website-custom.svg) | ![Two-line website](docs/assets/website-two-line.svg) |

| 3D game (5 lines) | 3D animation (code-written) |
|---|---|
| ![3D game](docs/assets/game.svg) | ![3D animation](docs/assets/3d-animation.svg) |

| Android app preview |
|---|
| ![Android app preview](docs/assets/android-app.svg) |

---

## Platform proof

Measured and verified, with the proof level stated for each:

| Platform | Status | Proof |
|---|---|---|
| Linux x86_64 | ✅ Full language, native | Self-hosted compiler, bootstrap byte-identical, full test gates |
| Windows x86_64 | ✅ Compiler host proven on real Windows | os-equal run #11 (2026-12-29, 1f0782d): windows-latest green end to end — version, hello, Score is 95, run, website serve + curl. Unsigned, SmartScreen warning expected |
| macOS arm64 | ⚠️ Compiler host built, proof pending | Host built from same self-hosted source; os-equal run #11 Mac job never got a runner (GitHub macOS arm64 capacity, cancelled queued), so Mac proof is still pending. No Mac GUI yet; web single-threaded |
| Android (pure APK) | ✅ Real-phone pass | Pure Scargox APK v2.0 opens on Redmi 9, all tabs working, screenshots 2026-12-22 |
| Android (emulator) | ✅ Pass | 32-bit ARM emulator, first frame drawn, full UI |
| ARM64 | ✅ Emulated pass | 161/161 tests under qemu-aarch64: website server, SQLite, game, LLM |
| ARM32 | ✅ Emulated pass | qemu-arm harness ALL PASS against the shipped armeabi-v7a library |

Honest scope: Linux is full and proven. The Windows x86_64
compiler host is proven on real Windows (os-equal run #11,
2026-12-29, 1f0782d). The macOS arm64 host is built from the same
source; its real-runner proof is pending (run #11 Mac job never
got a runner — GitHub capacity) and proven equality on a real Mac
is not claimed yet. Emulator/qemu passes
are labelled as such and never presented as real-device passes. The
Redmi 9 pass is a real device, confirmed by the owner's screenshots.

---

## Honest comparison — wins and losses

Where Scargox wins (measured; era stated per row — 2026-12-20/21 rows are C-backend era until re-measured natively):

- **Startup:** 0.53 ms vs Rust 1.47 ms, C 1.17 ms, Go 2.6 ms.
- **Binary size:** 1,240 B hello vs Rust 289,760 B.
- **Compile time:** hello ~6–12 ms; no-op rebuild 11.4 ms vs Rust ~108 ms.
- **Lines/tokens:** website 2, game 5, LLM 3–4, Android 15; ~43% fewer
  tokens than Python, ~67% fewer than Rust on the measured tasks.
- **Ease:** plain English + friendly errors; learnable in a day.
- **Server:** 17,214 req/s at ~2 MB RAM locally, ahead of Go/Node in the
  measured set.
- **Runtime RAM:** 20 KB hello vs Rust 2,120 KB; dicts and arrays ahead
  in the measured workloads.
- **String doubling:** 0.55 ms vs Bun 7.41 ms (lazy rope).
- **Loop:** runtime-bound 5.89 ms vs C 6.47 ms; constant-bound closed-form
  0.42 ms vs C ~1.0 ms (2026-12-22).

Where Scargox loses today (stated, not hidden):

- **Libraries/ecosystem:** 903 libraries / 8733 functions vs Rust's
  ~150,000 crates and Python's ~500,000 packages. **Lose by far.** The
  plan is zero-install built-ins for the common 80%, then tested library
  batches with community growth.
- **Safety proof:** borrow/ownership checker + definite-error checks
  (84/84) + runtime checks, but **not Rust-equal** — no lifetimes, moves,
  thread-safety or formal proof.
- **Renderer:** ~4.0x faster frame measured 2026-12-22 (248.1 -> 61.8 ms,
  same scene/quality); still a software renderer, not GPU/AAA.
- **Tiny LLM lines:** PyTorch 58 lines vs Scargox 187 (manual backprop).
- **Targets:** Linux full; Windows x86_64 host proven on real
  Windows (os-equal run #11, 2026-12-29, 1f0782d), macOS arm64
  host built, proof pending (Mac job got no runner, capacity);
  no wasm target yet; rope strings not yet
  on ARM/Android/Windows/macOS runtimes.
- **Tooling:** no LSP/formatter/debugger maturity, no package registry,
  small hiring pool — the things companies need beyond speed.
- **Unmeasured:** Java/C# were not benchmarked (toolchains too heavy for
  the measurement VM at the time); no numbers are invented for them.
  Rattle was not run (research preview, no ready binary found, very
  heavy bootstrap), so no claim against Rattle is made.

### Scargox vs Blood (measured 2026-12-27, same machine)

Blood 0.0.24 and Scargox were measured on the same Linux VM (4 CPU,
8 GB RAM, shared/noisy; interleaved runs, medians, identical output
verified). Ahead and behind, both stated:

| Area | Blood | Scargox | Result |
|---|---:|---:|---|
| Hello lines (package included) | 9 | **1** | Scargox |
| Loop lines | 26 | **15** | Scargox |
| Website lines | 19 (small page) | **2** (full site) | Scargox |
| Hello binary | 106,192 B | **2,368 B** | Scargox ~45x smaller |
| Hello startup | 0.93 ms | **0.39 ms** | Scargox ~2.4x |
| Compile hello (cold) | 6.46 s | **0.049 s** | Scargox ~130x |
| Large codebase (~60k lines) first build | 41.0 s | **5.93 s** | Scargox ~6.9x |
| Large codebase one-line-change check | 89 ms | **57 ms** | Scargox |
| Large binary (`--small`) | 2,386,184 B | **2,321,704 B** | Scargox smaller |
| Loop runtime fib(38)+300M | **~1,303-1,428 ms** | ~1,372-1,449 ms | Blood ~5% faster |
| Web throughput, same page, close-mode | **~19,300-19,600 req/s** | ~17,500-18,300 req/s | Blood ahead; Scargox ~91-95% (rough parity concurrent, high keep-alive throughput) |
| Safety | ownership/lifetimes/effects default-on | opt-in `--strict-safety` / `--strict-proof` (fail-closed contract proof) | Blood ahead overall |
| Users/community | 8,000+ GitHub stars | ~1 star, no independent users found yet | Blood ahead by far |
| HTTPS server | TLS present (unaudited) | not implemented yet (HTTP; GitHub Pages site is HTTPS) | Blood ahead |

Scargox programming language by Vihan Labs is ahead on lines, binary
size, startup, compile speed and large-codebase incremental check;
behind on loop runtime, web close-mode throughput, default-on safety,
community size and HTTPS. No number here is a promise for other
machines or workloads.

## Update 2026-12-29: three operating systems, honestly

Scargox programming language by Vihan Labs: **903 libraries /
8733 functions**, zero install, plain English intact
(`set score to 95` + `print "Score is" and score` prints
`Score is 95`).

- **Linux x86_64: full and proven** — self-hosted compiler,
  bootstrap gen1 = gen2 = gen3 byte-identical, full test gates.
- **Windows x86_64 and macOS arm64 compiler hosts: built** from
  the same self-hosted Scargox source (`selfhost/native_pe.scargox`,
  `native_win.scargox`, `native_mac.scargox`), with installers
  (`packaging/install-windows.ps1`, `packaging/install-macos.sh`)
  and a CI workflow (`.github/workflows/os-equal.yml`) that runs
  the built compiler on real Windows and Mac runners.
- **Windows runner proof is done; Mac proof is pending** —
  os-equal run #11 (2026-12-29, 1f0782d) went green end to end on
  real windows-latest, so the Windows x86_64 compiler host is
  proven on real Windows. The run #11 Mac job never got a runner
  (GitHub macOS arm64 capacity, cancelled queued), so proven
  equality on a real Mac is **not claimed yet**. Structure tests
  on Linux (`tests/os_equal_test.py`) cross-build and parse the
  PE/Mach-O bytes; they do not by themselves prove execution.
- Builds are **unsigned**: expect Windows SmartScreen and macOS
  Gatekeeper warnings (verify the sha256, then allow it). macOS
  arm64 builds are ad-hoc signed, not notarized.
- **No Mac GUI yet**, and Mac web serving is **single-threaded**.
  See `packaging/PLATFORM-MATRIX.md` for the full matrix.

Nobody promises companies will switch languages for one benchmark.
Discord-class moves need ecosystem, safety guarantees, tooling,
stability and support. Scargox's path is: keep the measured wins, close
the stated gaps one by one, grow libraries with the community, and ship
small frequent updates so users never fear the language stopping.

---

## No cloud: self-hosting promise

**Scargox will not have its own cloud storage or server business.** Server
costs are exactly what a beginner should not have to pay.

- A website you build runs on **your** computer:
  `./scargox run site.scargox` — live on your machine, data in a local
  file/SQLite.
- An Android app stores data **on the phone**. No account, no upload.
- Your users' data never has to leave your machine, which is a security
  and trust advantage, not just a cost saving.

Honest limit: opening a home computer to the whole world needs a public
address/domain and the machine kept on. Self-hosting is the default
route; cloud is never forced. If Scargox earns money one day, the model
is support, pro tools, courses and sponsorship — not selling your data
a home on someone else's server.

---

## How the compiler works

- **Self-hosted:** the compiler is written in Scargox
  (`selfhost/*.scargox`, ~63,000 lines across the project). It compiles
  itself repeatedly with byte-identical output (bootstrap gen1 = gen2 =
  gen3).
- **Direct machine code:** x86_64 ELF, ARM64, ARM32/Android, Windows
  PE32+ and macOS Mach-O writers are all inside Scargox. The old Python
  compiler and C backend were deleted on 2026-12-21 (stage N4) after the
  native path passed every gate. `--emit-c` now returns a friendly error.
- **Optimizer:** ScarForge, Scargox's own optimizer by Vihan Labs,
  written in Scargox inside the compiler (`selfhost/sir.scargox`,
  `selfhost/optimizer.scargox`, `selfhost/native.scargox`): an embedded
  SIR (flat SSA intermediate representation) with constant folding,
  GVN/CSE and dead-code elimination over straight-line integer/boolean
  code, AST fold/branch/DCE, inlining, register allocation, loop
  rotation/unrolling, overflow-check elision where a guard proves
  safety, AVX2 SIMD kernels, dead-runtime elimination and selective
  runtime inclusion. Levels: `--fast` (default, all passes), `--safe`
  (cheap passes only), `--no-opt` (optimizer off), `--small` (tiny
  binary); `scargox scarforge passes` lists them, `--stats` shows what
  ran, and `SCARGOX_NO_SIR=1` / `SCARGOX_NO_INLDEEP=1` /
  `SCARGOX_NO_APPFAST=1` / `SCARGOX_NO_OPT=1` are kill switches
  (recursive inlining one level deeper and the literal-append
  fast entry are the newest passes).
  Overflow and div-zero folds are refused, so friendly runtime errors
  stay exact.
- **Runtime:** lazy heap arena, lazy rope strings, in-place tensor ops,
  bounds/overflow/div-zero checks that stay on in release builds and
  report friendly errors instead of crashing.
- **No AI inside:** Scargox does not depend on ADK or any agent to run;
  the language itself stands alone.

---

## Testing

```sh
python3 tests/run_tests.py          # main suite, 107 tests
python3 tests/security_test.py      # 53 security attacks
python3 tests/safety_test.py        # 84 borrow/safety checks
python3 tests/libraries_test.py     # 1844 library tests
sh selfhost/bootstrap.sh            # gen1=gen2=gen3 byte-identical
```

A feature counts only when it is built and tested. No fake work, no
simulated activity, no claim without measurement.

---

## Roadmap

In progress now (2026-12-22):

- Borrow checker deepening: thread-safety/formal proof (results replaced the
  placeholder in this README).
- Renderer 4× faster (same scene, same quality, measured before/after).
- Closing remaining behind-areas: libraries growth, constant-bound loop.

Planned, not claimed:

- Structs/classes, generics, modules/import improvements, closures,
  hash maps everywhere.
- Real Mac runner proof (CI green on a Mac runner; Windows already
  proven in os-equal run #11), Mac GUI, signed/notarized
  builds; wasm target.
- Website: server TLS (HTTPS), websockets, database helpers.
- Game: GLTF/OBJ model loading, textures, sound, physics, GPU path.
- AI: autograd, f16/bf16/int8 tensors, mmap data.
- Tooling: LSP, formatter, debugger polish, package registry,
  prebuilt installers for every OS, browser playground hosting.
- Rope strings on ARM/Android/Windows/macOS runtimes.

Launch stance: ship, then frequent small upgrades. The first version
does not need to be perfect, but basic things must not crash and every
claim must be true.

---

## FAQ

**Is Scargox really plain English?**
About 90% English with fixed, learnable sentences. It is not an AI that
understands any English sentence. Unknown sentences get a friendly error
with a hint.

**Is the 2-line website just a template?**
No single fixed template: purpose is inferred from name + tagline and
the palette, typography, layout, section order, pages and content are
composed for that purpose. The design knowledge is built into Scargox,
and we say so. Customize by composing helpers on top; write fully custom
code when you need it.

**How fast is it, really?**
Measured numbers with methods are in [Benchmarks](#benchmarks), including
the losses. Startup 0.53 ms, hello binary 1,240 B, server 17,214 req/s
locally, game scene 127 FPS. Workload scope matters — one test is never
turned into a universal claim.

**Is it safe like Rust?**
Not yet at Rust's level. Definite errors are rejected at compile time
(84/84), runtime checks stay on and fail friendly, and a
beginner-friendly borrow checker tracks alias groups. Lifetimes/moves/thread
proof do not exist yet and are not claimed.

**Do I need Python or a C compiler?**
No. The compiler is self-hosted Scargox with a shipped bootstrap seed.
Python/C were deleted from the tree on 2026-12-21.

**Does my app need the cloud?**
No. Websites and apps run on your own computer/phone; data stays local.
That is a permanent design rule, not a missing feature.

**Can AI agents write Scargox?**
Yes — compact mode uses ~43% fewer tokens than Python and ~67% fewer
than Rust on measured tasks, and errors are available as JSON.
Agents must default to the smallest correct
code.

**What does it cost?**
Nothing. Dual MIT + Apache-2.0, free forever, no paid tiers for the
language itself.

**Who made Scargox?**
Vihan, under **Vihan Labs**. Design decisions, rules and the final say
are Vihan's.

---

## Contributing

Scargox rules that must not break:

- Website in 2 lines, 3D game in 5 lines, LLM in 3–4 lines, Android app
  in 10–15 lines.
- Easy English first; compact mode for agents (few tokens).
- Small binary, fast build, fast runtime, low server load.
- Honest numbers only: measure, show medians, never hard-code benchmark
  answers or slow down rivals.
- No fake work: a feature counts only when built and tested.
- No cloud. Self-hosting is the trust promise.

Before sending a change:

```sh
python3 tests/run_tests.py
python3 tests/security_test.py
```

Both must pass. Add a test for every fix. After changing the compiler in
`selfhost/*.scargox`, rebuild `selfhost/scargox-stage3` natively and re-run
`sh selfhost/bootstrap.sh` (gen1 = gen2 = gen3 byte-identical). See
[CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

Library contributions are especially welcome — that is Scargox's biggest
stated gap, and the community is how it closes.

---

## Licence

Dual-licensed under **MIT** ([LICENSE-MIT](LICENSE-MIT)) and
**Apache-2.0** ([LICENSE-APACHE](LICENSE-APACHE)), same as Rust.
Copyright **Vihan Labs**. You may use Scargox under either licence.

---

## Credits

- **Vihan (Vihan Labs)** — creator, language design rules, final say on
  everything.
Scargox itself contains no AI, no ADK and no agent dependency.

---

<p align="center">
  <b>Scargox</b> — plain English, very few lines, fast native binaries, no cloud.<br>
  Made by <b>Vihan Labs</b> 🇮🇳
</p>
