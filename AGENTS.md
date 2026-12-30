# Scargox for AI agents — write correct Scargox in one read

## RULE 1: ALWAYS write the shortest Scargox that does the job

Default to the generator/helpers; never hand-write what Scargox
already generates. A full premium multi-page website (home, features,
about, contact form, API docs + JSON APIs, custom 404, nav, footer)
is **2 lines**:

```rust
website("Scargox", "Code without limits — coding that feels natural")
start(8080)
```

The 2 lines are purpose-built, not one fixed template: Scargox infers the purpose from name+tagline (restaurant, clinic, gym, salon, shop, portfolio, software, school, real estate, hotel, generic) and composes palette, typography, hero/layout, section order, pages and content for that purpose (restaurant: /menu+/book, clinic: /services+/book, gym: /plans+/trial, software: /features+/pricing). Deterministic seed: same input = same site, different purpose/name = visibly different site. Design knowledge lives inside Scargox; never claim template-free magic with nothing inside.


Targets: **website 2 lines, game 5 lines.** Never hand-write HTML
pages when the generator or helpers do it. Customize by composing,
not rewriting: start from the 2 lines, then add only what is custom
— `feature("Fast", "...")` (replaces default feature cards),
`theme("clean light")`, `page("/special", "...")` adds a page,
`page("/about", "...")` replaces a generated page, `api(...)` adds
an endpoint. Scale up to lots of custom code ONLY when the site
genuinely needs custom content/features beyond the generator — full
custom power stays, it is just not the default.

Scargox = Vihan's language. Compiles directly to native machine code
directly (x86_64 ELF; C backend and Python compiler deleted
2026-12-21, N4 — only Scargox underneath), no imports, no runtime
to ship. Two faces, same
compiler: **compact** (fewest
tokens, for agents) and **plain English** (for humans/beginners).

Run: `./scargox run file.scargox [-- args]` · Build: `./scargox build f.scargox -o f`
Dev checks: `--fast`/`--dev` · `--small` smaller native binary
(measured: large codebase 2,321,704 B vs Blood 2,386,184 B) · `--timings` native timings · `--emit-c` removed
(friendly error, rc=1) · Errors: `--json`
Pack: `./scargox pack f.scargox` → `f.scargoxz`, run it directly.
Speed (x86_64 native, 2026-12-29): constant-divisor `/`/`%` (and
`/=`/`%=`) compile to a magic-multiply + correction, not `idiv`;
overflow error blocks are cold-outlined behind one `jo`; dict
keys are pointer-compared when the same literal is looked up
again; string concat ropes above 256 bytes. Measured same-day
interleaved A/B on a loaded box (min of 15): `i%7` loop 100M
2.2x, fib(32) 1.15x, append-string loop ~10x, hello startup
0.28->0.17 ms/run, website binary -18%; web req/s and array
sum at parity. Not 100x -- honest numbers only.
Playground: `./scargox playground` · Voice: `./scargox voice "set x to five print x" --run`

## Compact syntax (prefer this when writing code)
```rust
x=95                       // no let/mut/semicolons/types needed
name="Vihan"
print("Score",x)           // space-joined, newline
print("Score: "+x)         // text+number joins
if x>90 { print("A") } elif x>50 { print("B") } else { print("C") }
for i in 1 to 10 { print(i) }        // inclusive
for i in 0..10 { }                   // exclusive; 0..=10 inclusive
repeat 3 times { print("again") }
while x>0 { x-=1 }                   // break/continue work
scores=[85,92,78]                    // fixed list; scores[0], len(scores)
for s in scores { print(s) }
fn add(a,b) { return a+b }           // types optional/guessed
fn sq(n) { n*n }                     // implicit return
fn f(a:i64)->i64 { return a*2 }      // typed form also works
```
Types: i64 i32 f64 f32 bool str. Cast: `x as f64`. Ops: `+ - * / % == !=
< <= > >= && || ! & | ^ << >> += -= *= /=`. Comments `//` or `#`.
Top-level code runs (no main needed); fn main() also works.

## Builtins
- IO: `print println write ask("? ") input() input_int() argc() arg(i)`
- Math: `sqrt pow abs min max floor ceil log exp tanh parse_int parse_float str_of_int str_of_float chr(code)`
- String: `len upper lower trim replace(s,a,b) count(s,sub) count_words(s) str_contains(s,sub) env("HOME") exit(0)`
- System/text: `substr(s,start,count) index_of(s,sub) starts_with ends_with run_cmd(cmd)->exit code print_err(s) append_file delete_file make_dir list_dir(path) current_dir() is_dir file_size rename_file pack_file unpack_file copy_file zip_append(zip,entry,file) tcp_listen/tcp_accept/tcp_read/tcp_write/tcp_close (127.0.0.1 only) fork_process() process_id() reap_children() wait_children() cpu_count() join_parts(dict,count) text_hash(s) file_mtime(path) write_bytes(path,dict,count) write_packed_bytes_at(path,arr,nbytes,offset) make_executable(path) float_bits(x) bits_float(n) array_new() array_push_int(a,v) array_push_str(a,s) array_get_int(a,i) array_get_str(a,i) array_set_int(a,i,v) array_set_str(a,i,s) array_len(a) array_clear(a) array_resize(a,n) array_join(a) byte_at(s,i) slice(s,start,count)`
- File: `read(path) save(path,text) read_file write_file file_exists`
- Random/time: `seed_random(42) random_range(lo,hi) time_ms() sleep_ms(n)`
- Big lists/tensors (growable, f64/f32): `zeros(n) ones(n) fill(n,v)
  zeros32 ones32 fill32` · index `w[i]`, `len(w)`, `push(w,v) pop(w)
  sum(w) dot(a,b)` · in-place ML: `matmul(o,a,b,m,k,n) matmul_at
  matmul_bt relu(x) softmax(x,rows,cols) adam(w,g,m,v,lr,step)
  rand_fill(x,scale) zero(x) add_to(d,s) copy_to(d,s) scale(x,s)
  attention(o,q,k,v,probs,seqs,T,D,heads) attention_grad(...) embed
  embed_grad add_bias bias_grad relu_grad`
- Parallel/render (x86_64 native): `shared_zeros(n)` (MAP_SHARED f64
  list; forked children share writes, do not push from children)
  `copy_range(dst,src,start,count) zero_range(dst,start,count)`
  `raster_spans(fb,zb,rec,par)` (screen-space triangle records,
  32 f64 each; par=[count,width,y0,y1,zsign]) and
  `downsample_pack(fb,packarr,par)` (par=[RW,RH,W,y0,y1], RW=1.5W;
  2 RGB pixels packed per int-array element for
  write_packed_bytes_at). Record layout: see rt_raster_spans in
  selfhost/native_sys.scargox.
- Website (2 lines, full site): `website(name, tagline)` generates
  home/features/about/contact->thanks/API docs+/api endpoints/404,
  premium dark theme, nav+footer; then `start(8080)`. Customize
  before start: `feature(title,desc)` (own feature cards replace
  defaults), `theme(...)`, `page(path,html)` add/replace a page,
  `api(path,json)`, `not_found(html)`. English:
  `make a website for "X" with tagline "..."` +
  `start website on port 8080`.
- Website (custom): `theme("modern dark"|"clean light"|"sunset")
  page(path,html) api(path,json) not_found(html)
  static_files("public") start(8080)`
  Premium design helpers (return HTML text): `hero(title,sub,btn,path)`
  `section(title,sub)` `grid(cards_html)` `statband(stats_html)`; CSS
  classes `.hero .lead .stats .stat .grid .card .btn .btn.ghost .kicker`.
  Multi-line strings work: literal newlines inside "..." and
  triple-quoted \"\"\"...\"\"\" — write page HTML naturally.
  Placeholders in html: `{name|friend}` query/form, `{visits}` cookie
  counter, `{cookie_x}`. Static at `/static/file`.
- Game: `game("Title") trees(24) coins(12) houses(5) play()` — 3D
  humanoid, WASD/arrows, space jump, coins+score, X11 window or
  headless (`SCARGOX_GAME_FRAMES=300 SCARGOX_GAME_SHOT=out.ppm`;
  `SCARGOX_GAME_W/H` resolution, `SCARGOX_GAME_THREADS` render threads).
- Anime (x86_64 native): a full custom 40-second, six-scene anime
  is about 23 lines; `auto_anime("Title|40|kitchen warm morning,station rainy evening,street sunset,park sakura morning,rooftop night,village morning")`
  + `export_video("out.mp4")` is 2 lines. Core calls (all void):
  `anime(title,seconds)` `episode(spec)` `scene("Name|place|mood|seconds")`
  `shot(spec)` `character("Name|hair|outfit|height_cm|style words")`
  `act(name,action)` `rig(name,spec)` `keyframe(name,spec)`
  `ik(name,spec)` `expression(name,emotion)` `outfit(name,spec)`
  `mocap(name,csv_path)` `camera(spec)` `camera_key("t,zoom,x,y;...")`
  `lens(spec)` `focus(name)` `particles(spec)` `weather(spec)`
  `vfx(spec)` `rain(amount)` `steam(place)` `transition(kind)`
  `place(spec)` `layer(spec)` `grade(spec)` `dialogue(name,line)`
  `subtitle(spec)` (or `subtitle("hi|text")` language tracks)
  `music(spec)` `sound(spec)` `voice(name,path)` `title_card(text)`
  `credits(spec)` `fps(n)` `export_video(path)` `export_frames(dir)`
  `turnaround(name)` `quality_check()` `auto_anime(spec)`.
  Places include kitchen, classroom, bedroom, train interior,
  station, beach, forest/park, village, rooftop, street/city and
  mountains; moods include morning, sunset, night, rain and warm.
  Actions include idle, walk, run, jump, wave, bow, sit, cook,
  dance, point, look up/down, cry, laugh, fight, kick, umbrella
  and turnaround. Frames are rendered by Scargox at 640x360;
  MP4 encode/mux and audio mixing use ffmpeg when present (the
  export message says so; there is no native H.264 encoder).
  Scenes render as cached segments in `<out>.cache/`, so a rerun
  resumes and only changed scenes re-render.

## Plain English (humans; more tokens — avoid in agent code)
```rust
set score to 95
print "Score is" and score
if score is greater than 90 then
    print "Excellent"
otherwise
    print "Keep trying"
end
repeat 3 times
    print "Scargox"
end
for each number from 1 to 10
    add number to total
end
define double with number
    return number times 2
end
set answer to double with 21
make a page at home with heading "Hello" and text "Welcome"
add a hero to home with heading "Hello" and text "Welcome" and button "Learn" to learn
add a section to home with heading "Why" and text "Because"
start website on port 8080
```
Also: add/subtract/multiply/divide/increase/decrease, plus/minus/times/
divided by, is equal to/not equal to/at least/at most, while...end,
list of 1 and 2, length of x, word count of x, number of x, sum of w,
zeros with size n, fill32 with size n and value v, ask name "Name? ",
for each argument...end (argument = text), use the modern dark theme,
make a game called "X", add 24 trees, start the game, stop/skip.
English+compact mix freely in one file. English is a defined sentence
set, NOT free-form natural language.

## Patterns
```rust
// website, 2 lines, full premium multi-page site auto
website("Scargox", "Code without limits — coding that feels natural")
start(8080)

// website custom pages, 5 lines, themed + nav + responsive CSS auto
theme("modern dark")
page("/","<h1>Hello</h1>")
page("/about","<h1>About</h1>")
api("/api",'{"ok":true}')
start(8080)

// file tool
t=read("notes.txt")
print(count_words(t),len(t))
print(upper(trim(t)))

// tensor + Adam step
w=fill32(1000000,0.5); g=fill32(1000000,0.001)
m=zeros32(1000000); v=zeros32(1000000)
adam(w,g,m,v,0.001,1)
print(sum(w))

// CLI sum
total=0
for i in 1..argc() { total+=parse_int(arg(i)) }
print(total)
```

## Libraries + ecosystem (use these, don't hand-write)
RULE: before writing helper code, check `./scargox libs`. Import in
1 line: `import "math"` or `use the math library`. Libraries
(903 libraries, 8733 functions, zero install): math, strings, json, http, csv,
time, random, ai, web, testing, files, dates, patterns, crypto,
image, audio, data, validation, money, units, color, geo, text,
gamekit, stats, urls, search, graph, encoding, hash, semver, config, retry, markdown, i18n, shapes, finance, words, bits, paths. Examples in
libraries/examples/. `./scargox add <lib|folder|git-url>` installs
into scargox_packages/ + scargox.toml; `./scargox fmt file` formats.
Built-ins now include:
- dict: `d=dict(); set_key(d,"score",95); get_num(d,"score")`
  `get_str(d,"name") has_key(d,"x") len(d)`
- record: `record Point { x, y }` then `p=Point(3,4); p.x=p.x+1`
- JSON: `json_parse(text)`, `json_num(text,"user.score")`,
  `json_str(text,"city")`
- HTTPS client: `https_get(url)` (cert verified, proxy aware)
- SQLite: `db_open("app.db") db_exec(sql) db_query(sql)`
- LLM (3 lines): `model=llm(text)` / `train(model,300)` /
  `print(generate(model,"vihan "))` (+ llm_params, llm_loss).
  Big LLM (4 lines, examples/llm/big-llm.scargox):
  `model=llm(text,512,64,8,2)` = 4.25M params (width, context,
  heads, layers - all yours, not a template); init/batch/lr
  auto-scale by width so big models train instead of NaN.
- import local files: `import "helper"` / `import "helper.scargox"`

## Errors to avoid
- No classes/generics/closures yet. Records have numeric fields
  unless typed (`record User { name: str, score }`).
- Dynamic lists are numeric (f32/f64) only; name them before indexing:
  `w=zeros32(10); w[0]=1` (not `zeros32(10)[0]`).
- Function params cannot be dynamic lists yet; keep tensors in main
  or use builtins. Top-level vars are NOT visible inside functions.
- String `len` = bytes. `byte_at(s,i)` outside 0..len-1 returns 0 and `slice(s,start,count)` clamps to the end (never segfault/leak); `read()` of a binary file keeps its true length, so byte_at/slice cross NUL bytes up to the file size. A record/dict/big-list value only fits its own kind of slot (dict<->llm excepted): record-as-dict or dict-as-number is a friendly compile error, never pointer garbage. Release mode: bounds + div-zero checks ON
  (friendly error with line; loop-proved indexes skip checks at
  zero cost). Overflow/div-zero/bad-shift/float-cast checks are
  ON in release too (friendly error, never garbage/crash).
  Compile-time safety pass (validate.scargox, 2026-12-21)
  rejects definite errors at check/build: known index/size/
  arithmetic errors and mutating a list while a for-each loop
  reads it (borrow-lite). Still no borrow
  checker / ownership / formal proof like Rust/Rattle.
- Website: multi-threaded HTTP server (worker pool, keep-alive,
  response cache, bounded queue + 503 overload, slow-client
  timeouts, traversal/method/body guards; HTTPS client exists,
  server TLS + websockets not yet). SQLite DB built in.
- Android app: app()/tab()/card()/item()/toggle()/form()/button()/
  make_app() lines, build with `-o name.apk` (glassmorphism,
  local data only, no INTERNET permission unless web/fetch/video/
  map rows are used; permissions are least-privilege per row kind).
  Example:
  examples/android-app.scargox (15 lines).
- Windows/macOS (updated 2026-12-29): `build f.scargox -o f.exe
  --windows` = own PE32+ writer (selfhost/native_pe.scargox +
  native_win.scargox), no C/MinGW; `build f.scargox -o f --macos`
  = own arm64 Mach-O writer (native_mac.scargox) with in-Scargox
  ad-hoc code signature. General programs and the compiler itself
  now cross-build for both from the same self-hosted source;
  Linux x86_64 is full and proven. Windows x86_64 compiler host
  is PROVEN on real Windows (os-equal run #11, 2026-12-29,
  1f0782d, windows-latest green end to end). macOS arm64 host
  proof is PENDING: the run #11 Mac job never got a runner
  (GitHub capacity, cancelled queued) -- never claim proven
  equality on a real Mac until a Mac runner goes green. Builds
  unsigned
  (SmartScreen/Gatekeeper warnings; verify sha256). No Mac GUI
  yet; Mac web serving single-threaded. Earlier subset proof:
  real Windows hello+GUI and real Mac hello passed 2026-12-21.
  Page bodies fixed at registration; per-request = placeholders.
- Game needs X11 headers/lib to compile; headless render works
  without a display. Character is built-in low-poly, not Blender art.
- Errors are friendly with line:column, underline, solution; use
  `./scargox check file.scargox --json` for machine-readable errors.

## Honest limits
Compiler is self-hosted: written in Scargox itself in selfhost/
(see SELF-HOSTING.md and NATIVE-BACKEND.md). The `./scargox` launcher
prefers `selfhost/scargox-stage3`; native machine code is the default
build path (`--native` is an alias, `--native-only` strict), build is
validate-first, and plain `check` is codegen-free (validate.scargox).
`--emit-c` is removed (friendly error, rc=1); `--small` builds a
smaller native binary; `--timings` reports native timings. Native hello measured
2,256 B (2026-12-21, shipped stage3). Honest limits: N2/N3/N4 done
(C/Python deleted, native bootstrap gen1=gen2=gen3 byte-identical,
shipped stage3 binary in git), N5 still unchecked — Android APK
default is still Kotlin+SDK until the native APK is tested on
Vihan's Redmi 9, and ARM64 execution is qemu-proven (161/161,
2026-12-21; real hardware = Redmi 9 test pending). The native
APK is universal (arm64-v8a + armeabi-v7a ARM32, 2026-12-21)
so 32-bit-userspace phones (India Redmi 9) can install it;
ARM32 .so is qemu-arm harness-proven, not phone-proven.
Not final, nothing published.
Package basics + formatter exist; no
LSP/Android/graphics beyond built-in game/formal proof yet, and the
library count (903 libraries / 8733 functions) is far below Rust
crates/Python packages — the win is zero-install built-ins, not count. Measured benchmarks:
benchmarks/COMPARISON-V3.md, TOKENS.md, SIZE.md.

## Dense custom code — har line 15-20 Python lines ka kaam

Custom code bhi dense hona chahiye, sirf generator nahi. Python-style
boilerplate Scargox me mat likho. Ek line = ek powerful primitive,
spec mini-language: items `;` se, fields `|` se. Layout/CSS/JS/
validation defaults built-in, control spec me rehta hai:

```rust
brand("FitTrack Pro")
theme("modern dark")
page("/", hero("Train smarter", "AI coaching in one app.", "Plans", "/plans") + strip("No joining fee; Free trial") + stats("5k+|members;4.9|rating") + block("Programs", "Pick your path", cards("Strength|Barbells.|₹1,499/mo;Yoga|Daily mobility.|₹999/mo")) + chart("Jan|42;Feb|55;Mar|61") + quotes("Down 9 kg.|Vikram T.") + cta("Free trial", "First week free.", "Join", "/join"))
page("/plans", pricing("Starter|₹999/mo|Gym access,App;Pro|₹1,499/mo|All classes,Coach,Nutrition") + table("Feature|Starter|Pro;Classes|1/week|Unlimited") + faq("Joining fee?|No.;Pause?|Yes, 30 days."))
page("/classes", searchbox("Power Yoga|Mon 7am;Spin|Tue 6pm") + tabs("Beginners|Foundation first.;Advanced|Heavy compounds."))
page("/join", form("/thanks", "Name:text, Email:email, Goal:select:Fitness|Muscle, Message:textarea"))
store("/thanks", "leads.txt", hero("Welcome, {name|friend}!", "Booked.", "Home", "/"))
start(8080)
```

Primitives: `cards menu pricing gallery quotes faq stats table chart
steps checklist strip searchbox tabs paginate(spec,per) form cta
block brand store` + purane `hero section grid statband page api
theme`. `form` = labels + HTML5 validation + styling; `store` =
submission local file me append + thanks page `{field}` placeholders
ke saath (self-hosted, cloud nahi). Proof: `benchmarks/dense-custom/`
— poori custom site **9 Scargox lines** vs equivalent Python
**384 lines** (42x lines, ~7x chars/tokens; Scargox lines lambi hoti
hain kyunki spec unhi me hota hai — ratio honestly dono number se
batao). Game/app bhi dense: game 5 lines, Android app 15 lines.

## Update 2026-12-29 (honest status for agents)

Scargox programming language by Vihan Labs: 903 libraries / 8733
functions. Vs Blood (measured 2026-12-27, same machine): ahead on
lines, binary size, startup, compile speed and one-line-change
check (57 ms vs Blood 89 ms); behind on loop runtime (~5%), web
throughput (91-95% of Blood sequential close-mode, rough parity
concurrent), default-on safety (Blood ahead overall), users
(Blood 8,000+ stars vs Scargox ~1) and HTTPS serving (not
implemented yet for Scargox-served sites). Three OS: Linux full;
Windows x86_64 compiler host proven on real Windows (os-equal
run #11, 2026-12-29, 1f0782d); macOS arm64 host built from the
same self-hosted source, proof pending (Mac job got no runner,
capacity) — do not claim proven equal on a real Mac.
Unsigned SmartScreen/Gatekeeper warnings; no Mac GUI; Mac web
single-threaded. Plain English intact.
