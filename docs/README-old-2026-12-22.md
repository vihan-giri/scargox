# Scargox v5 — plain English, easy to write, fast to run

Vihan ki apni coding language — naam **Scargox** (Vihan ne 2026-12-20 ko
choose kiya). **All-rounder / general-purpose** banne ke liye design ki
gayi hai: games, apps/tools, web/server, AI/data aur system programming,
ek hi language me.

**Beginner ke liye easy:** Rust jaisi hard nahi hai. Koi `fn main`
likhne ki majboori nahi, koi semicolon nahi, koi type likhne ki tension
nahi. Ek beginner ek din me seekh sakta hai —
[LEARN-IN-1-DAY.md](LEARN-IN-1-DAY.md) tutorial dekho, aur
`examples/easy/` me 13 chhote programs hain, plus `examples/llm/tiny-llm.scargox` (apna chhota LLM) aur `examples/game/`.

```rust
set name to "Vihan"
set score to 95
print "Hello" and name
if score is greater than 90 then
    print "Excellent"
end
```

Ya purane easy style me bhi:

```rust
name = "Vihan"
score = 95
print("Hello", name)
print("Score: " + score)

for i in 1 to 5 {
    print("Round", i)
}

fn add(a, b) {
    return a + b
}
print(add(10, 20))
```

**Speed ka sach (measure kiya hua, 2026-12-20):** neeche wale numbers
us samay ke C-backend path ke hain (C me transpile + `cc -O3
-march=native`). Ab default build path native machine code hai
(launcher `selfhost/scargox-stage3` prefer karta hai, `--emit-c` removed
— friendly error rc=1); native numbers alag se measure karke hi claim
honge, purane numbers native par lagu mat samjho. Rust 1.100.1 aur Python 3.12 se poora comparison
`benchmarks/FULL-COMPARISON.md` me hai. Short me: fib+loop me Scargox
Rust se ~9% aage (1058 vs 1165 ms), tensor Adam me ab Scargox aage hai
(126-148 vs Rust f32 141 ms, 5M x4, 10 steps), Python compute me 10x+ peeche hai. No-op rebuild
Scargox 7.7 ms vs Cargo 23.7 ms. Binary hello: Scargox 16 KB, Rust
1.9 MB. Rattle chalaya nahi gaya — usse tez hone ka koi claim nahi.

Language kisi AI tool par depend nahi karti: ADK, Claude ya agents iske
andar nahi hain aur chalane ke liye nahi chahiye. Normal native build
ke liye Python/cc nahi chahiye; Python compiler aur C backend
2026-12-21 ko N4 deletion me delete ho gaye (compiler khud Scargox
me hai, shipped native binary `selfhost/scargox-stage3`). Bana hua binary akela chalta hai. Android APK default abhi
Kotlin+SDK hai jab tak native APK Redmi 9 par test nahi hota; ARM64 execution qemu par proven hai (2026-12-21, 161/161); Redmi 9 hardware test baaki hai.

## Chalana kaise hai

```sh
cd ~/workspace/projects/scargox

./scargox run examples/easy/01-hello.scargox   # compile + run, ek command
./scargox build examples/hello.scargox -o hello  # sirf binary banao
./hello                                       # binary akela chalega

./scargox build examples/hello.scargox --fast     # dev mode checks
./scargox build examples/hello.scargox --small    # accepted, native me no-op (already small)
./scargox playground                             # browser editor http://localhost:8765
./scargox voice "set score to ninety five print score" --run
./scargox pack program.scargox                    # program.scargoxz (compressed bundle)
./scargox check program.scargox --json            # machine-readable error
./scargox build examples/hello.scargox --timings  # native build timings
# --emit-c removed hai: friendly error, rc=1 (generated C ab nahi banta)
```

Build cache: source change nahi hua to dobara build cache se turant
milta hai. Band karna ho to `SCARGOX_NO_CACHE=1`.

## Plain English mode (v4) — 90% English, symbols lagbhag nahi

Scargox me ab seedha English sentences me program likh sakte ho.
Slash, bracket, underscore jaise symbols ki lagbhag zaroorat nahi —
sirf text ke aas-paas quotes lagte hain. Example
(`examples/easy/10-english.scargox`, symbols sirf 4.2% hain, wo bhi
sirf quotes):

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

Website bhi English me (`examples/easy/11-english-website.scargox`,
symbols 4.8%, sirf quotes):

```rust
make a page at home with heading "Hello from Scargox" and text "Welcome to my website"
make a page at about with heading "About me" and text "This website is made in Scargox"
make a page at hello with heading "Hello friend" and name from address
start website on port 8080
```

English sentences jo chalte hain:

| Sentence | Matlab |
|---|---|
| `set score to 95` / `score is 95` | variable banao/badlo |
| `add 5 to score` / `subtract 5 from score` | jodo/ghatao |
| `multiply score by 2` / `divide score by 2` | guna/bhaag |
| `increase lives by 1` / `decrease lives by 1` | badhao/kam karo |
| `set total to price plus tax` | plus, minus, times, divided by, multiplied by |
| `print "Score is" and score` | print, `and` se jodo (`say`/`show` bhi) |
| `if score is greater than 90 then ... otherwise ... end` | greater/less than, equal to, not equal to, at least, at most |
| `repeat 3 times ... end` | dohrao |
| `for each number from 1 to 10 ... end` | ginti wala loop |
| `for each value in scores ... end` | list ke har item par |
| `while lives is greater than 0 ... end` | jab tak |
| `set scores to list of 10 and 20 and 30` | list banao |
| `print length of scores` | list/text ki lambai |
| `define double with number ... return number times 2 ... end` | apna function (`give back` bhi chalta hai) |
| `set answer to double with 21` | function chalao |
| `ask name "Your name? "` | user se poochho |
| `make a page at home with heading "..." and text "..."` | website page (link to about saying "About", name from address bhi) |
| `make an api at status with message "ok"` | JSON jawab |
| `start website on port 8080` | website shuru karo |
| `stop` / `skip` | loop roko / agla round |

English, easy aur Rust-style — teeno ek hi file me mix kar sakte ho.

**Sach baat:** ye free-form English samajhne wala AI nahi hai. Upar
wali tay sentences hi chalte hain; koi bhi random English sentence
likh doge to Scargox use nahi samjhega, error dega hint ke saath.

## Easy syntax (beginner ke liye)

| Cheez | Example |
|---|---|
| Print | `print("Hello", name)` — har print nayi line par |
| Variable | `score = 95` phir `score = score + 5` (let/mut ki zaroorat nahi) |
| Text + number | `print("Score: " + score)` |
| If | `if marks >= 90 { } elif marks >= 75 { } else { }` |
| And/or/not | `if age >= 18 and age < 60 { }` |
| For loop | `for i in 1 to 10 { }` (1 aur 10 dono aayenge) |
| List loop | `for score in scores { print(score) }` |
| Repeat | `repeat 3 times { print("again") }` |
| While | `while lives > 0 { lives = lives - 1 }` |
| List | `scores = [85, 92, 78]` phir `scores[0]`, `len(scores)` |
| Function | `fn add(a, b) { return a + b }` — type likhna optional |
| Chhota function | `fn square(n) { n * n }` — last line hi jawab |
| Input | `name = ask("Your name? ")` / `n = input_int()` |
| Comments | `// comment` ya `# comment` |
| Semicolon | optional hai — likho ya na likho, dono chalega |

Galti ho to error simple English me milta hai, line number aur fix ke
hint ke saath:

```
Oops! I don't know the variable 'scroe' yet
  --> program.scargox:3
  Hint: Did you mean 'score'? Check the spelling.
```

Top-level code aur `fn main()` dono likhe hon to top-level code pehle
chalta hai, phir main. Functions kahin bhi likho — upar ya neeche,
call chalega.

## Advanced syntax (Rust-style, ab bhi chalta hai)

Saare v1 programs v2 me bhi chalte hain.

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

| Cheez | Example |
|---|---|
| Function with types | `fn add(a: i64, b: i64) -> i64 { return a + b; }` |
| Variable with type | `let x: f64 = 1.5;` (`let`/`let mut` ab optional hain) |
| Types | `i64`, `i32`, `f64`, `f32`, `bool`, `str` |
| Print variants | `println(x)` = `print(x)`; `write(x)` nayi line nahi deta |
| For range | `for i in 0..10 { }` (10 nahi aayega), `for i in 1..=10 { }` |
| Break/continue | `break` / `continue` |
| Array | `let a = [10, 20, 30]; println(a[1], len(a));` |
| String join | `let s = "Hello" + ", " + "world";` |
| Constant | `const MAX = 100` (type optional) |
| Cast | `let x = 7 as f64 / 2 as f64;` |
| Operators | `+ - * / % == != < <= > >= && \|\| ! & \| ^ << >>` aur `+= -= *= /= %= ^= &= \|= <<= >>=` |
| Numbers | `42`, `1_000_000`, `0xFF`, `0b101`, `3.14`, `1e6` |

Type checking hai: number wale variable me text daalne jaisi galti par
saaf error milega line number ke saath, crash nahi.

**Type guessing ki limit (sach baat):** function ke parameter par type
na likho to Scargox guess karta hai — text ke saath use ho raha hai ya
call me literal diya hai to wahi type, warna whole number (`i64`).
Return type `return` wali line se guess hota hai. Agar guess galat
lage to type saaf likh do: `fn greet(who: str) -> str { ... }`.

## Built-in functions

- **Print/input:** `print(...)`, `println(...)`, `write(...)` (nayi line
  nahi), `ask("sawal? ")`, `input()`, `input_line()`, `input_int()`
- **Math:** `sqrt(x)`, `pow(a, b)`, `abs(x)`, `min(a, b)`, `max(a, b)`,
  `floor(x)`, `ceil(x)`
- **String:** `len(s)`, `upper/lower/trim(s)`, `replace(s, a, b)`,
  `count(s, part)`, `count_words(s)`, `str_contains(s, part)`,
  `str_of_int(n)`, `str_of_float(x)`, `parse_int(s)`, `parse_float(s)`,
  `chr(code)`, `env("HOME")`, `exit(0)`
- **Math extra:** `log(x)`, `exp(x)`, `tanh(x)`
- **Big lists / tensors:** `zeros(n)`, `ones(n)`, `fill(n, v)`,
  `zeros32/ones32/fill32` (f32), index `w[i]`, `len(w)`, `push/pop`,
  `sum(w)`, `dot(a, b)`, aur ML core: `matmul`, `matmul_at`,
  `matmul_bt`, `relu`, `softmax`, `adam(w, g, m, v, lr, step)`,
  `attention`, `embed`, `rand_fill`, `zero/add_to/copy_to/scale` —
  sab in-place, koi temporary copy nahi. English me bhi:
  `set weights to fill32 with size 1000 and value 0.5`,
  `print sum of weights`.
- **Game:** `game("Title")`, `trees(n)`, `coins(n)`, `houses(n)`,
  `play()` — neeche game section dekho
- **Random/time:** `seed_random(42)`, `random_range(1, 101)` (upar wala
  number nahi aata), `time_ms()`, `sleep_ms(100)`
- **File:** `read(path)`, `save(path, data)`, `read_file(path)`,
  `write_file(path, data)`, `file_exists(path)`
- **Args:** `argc()`, `arg(1)`
- **Website:** `theme("modern dark")`, `page(path, html)`,
  `api(path, json)`, `not_found(html)`, `static_files("public")`,
  `start(port)` — neeche wala section dekho

## Website — sirf 2 lines, poori premium site

Website Scargox ke andar built-in hai. Koi import nahi, koi framework
install nahi. **Poori premium multi-page website sirf 2 lines hai:**

```rust
website("Scargox", "Code without limits — the beginner-friendly language that makes coding feel natural")
start(8080)
```

Ye ek fixed readymade template nahi hai. Scargox naam + tagline se
site ka purpose samajhta hai (restaurant, clinic, gym, salon, shop,
portfolio, software, school, real estate, hotel, generic) aur usi
purpose ke hisaab se palette, typography, hero/layout, section
order, pages aur content compose karta hai: restaurant ko
`/menu` + `/book` (table booking), clinic ko `/services` + `/book`
(visit booking), gym ko `/plans` + `/trial`, software ko
`/features` + `/pricing`. Same input = same site (deterministic
seed); alag purpose/naam = saaf alag site. Design knowledge Scargox
ke andar hai — template-free magic ka jhootha claim nahi. Saath me
about/story, contact form -> thanks, API docs + `/api`,
`/api/info` (purpose ke saath), `/api/features`, `/api/status`,
custom 404, nav, footer. Proof: `benchmarks/anti-template/` me
7 alag industries ki 2-line sites ke screenshots + HTML. Chalao: `./scargox run examples/two-line-website.scargox`
(screenshot: `benchmarks/two-line-website-screenshot.png`).
English me bhi 2 lines: `make a website for "Scargox" with tagline
"..."` + `start website on port 8080`.

Lines ka sach: yahi site Claude ne Scargox me **338 lines** me aur
ChatGPT ne **453 lines** me haath se likhi thi — generator se ab
**2 lines**, aur design unse saaf (ek hi hero, emoji-spam nahi).

**Customize karna ho to 2 lines se shuru karo, sirf custom hissa
jodo** (`start` se pehle): `feature("Fast", "...")` apne feature
cards (defaults ki jagah), `theme("clean light")` look badlo,
`page("/special", "...")` naya page, `page("/about", "...")`
generated page replace, `api(...)` naya endpoint. Badi/custom
website chahiye to poora custom code likhna bhi allowed hai —
generator default hai, bandish nahi. Generated copy generic hoti
hai (naam/tagline se banti hai); bilkul apna content chahiye to
wo lines likhni padengi.

Custom pages haath se likhne hon to aise:

```rust
name = "Vihan"
page("/", "<h1>Hello from Scargox</h1><p>Welcome to " + name + "'s website.</p>")
page("/about", "<h1>About</h1><p>This website is made in Scargox.</p>")
page("/hello", "<h1>Hello, {name|friend}!</h1>")
api("/api", '{"ok": true, "language": "Scargox"}')
not_found("<h1>404 - Page not found</h1>")
start(8080)
```

Chalao: `./scargox run examples/easy/09-website.scargox`, phir browser me
`http://localhost:8080/` kholo. Roko: Ctrl+C.

- `page(path, html)` — ek page. Variable jodna ho to `"..." + name + "..."`.
- `{name|friend}` — address me `?name=Vihan` aaya to wo naam, nahi to
  "friend". Form se bheja naam bhi yahi aata hai. Naam HTML-escape
  hota hai, taaki koi `<script>` ghusa na sake.
- `api(path, json)` — JSON jawab, sahi Content-Type ke saath.
- `not_found(html)` — galat address par ye page, 404 status ke saath.
- `start(port)` — server shuru. `SCARGOX_PORT` environment variable se
  port badal sakte ho (testing/deployment ke liye).

**Beautiful by default (premium theme):** ek line
`theme("modern dark")` (ya `"clean light"`, `"sunset"`) aur poori
website professional dikhti hai — badi typography wala hero, stat
band, feature grid, glass cards, sticky nav (pages se auto, brand
full "Scargox"), hover states, mobile-friendly. Design helpers:
`hero(title, sub, btn, path)`, `section(title, sub)`,
`grid(cards)`, `statband(stats)` — English me bhi:
`add a hero to home with heading "..." and text "..."`.
Multi-line text bhi chalta hai: `"..."` ke andar asli newlines, ya
triple-quote — page HTML natural tareeke se likho. Example
`examples/easy/12-beautiful-website.scargox` sirf 6 lines hai, aur
`examples/big-website.scargox` poori 500-line website hai
(screenshot: `benchmarks/big-website-screenshot.png`).
Flask me itni hi sundar site ke liye CSS/template milake ~60+ lines
lagengi; Scargox me theme built-in hai.

Aur features: `static_files("public")` se `/static/style.css` jaise
files serve hote hain, `{visits}` cookie counter hai, `{cookie_name}`
cookie padhta hai, form/query naam `{name|friend}` se aata hai
(HTML-escape ke saath).

Speed (measure kiya, same page, is machine par): Scargox **6067
req/s** (1 client) / 3661 req/s (10 clients), Python http.server
(threading) 2511 / 1399 req/s — Scargox ~2.5x tez. Flask is machine
par installed nahi hai, isliye uska number claim nahi kiya.

Lines ka comparison (same website): **Scargox 7, Python/Flask 26,
Rust/axum 51** code lines — detail `benchmarks/WEBSITE-LINES.md` me.

Website server ab multi-threaded hai (worker pool, keep-alive,
response cache): bhaari load (50 clients) par naapa gaya
~17,000-18,000 req/s, ~36-40% ek CPU core, sirf 2 MB RAM —
Go (~9,600-12,500 req/s, 13 MB) aur Node (~8,800-12,200 req/s,
83 MB) se aage, is machine par. Detail: benchmarks/MULTILANG.md.
Limits (sach): HTTP server hai (HTTPS client hai, server TLS abhi
nahi), websockets abhi nahi.

## Examples

- `examples/two-line-website.scargox` — poori website, sirf 2 lines
- `examples/easy/` — beginner ke 14 programs: hello, variables, if,
  loops/table, list, function, chhota game, file, website,
  plain English, English website, beautiful website, 3D game.
- `examples/llm/tiny-llm.scargox` — apna tiny LLM (transformer).
- `examples/game/coin-world.scargox` — 3D game compact style me.
- `AGENTS.md` — AI agents ke liye one-page cheat sheet.
- `playground/` — browser editor (error line highlight + fix button).
- `examples/` — v1 programs: `hello.scargox`, `fibonacci.scargox`
  (recursion), `table.scargox`, `arrays.scargox`, `game_score.scargox`,
  `strings_math.scargox`, `file_tool.scargox`, `args_input.scargox`.

## Tests aur benchmarks

```sh
python3 tests/run_tests.py            # 105 tests, exact output + website/playground/game/LLM checks
python3 benchmarks/run_benchmarks.py  # runtime + compile time, RESULTS.md
```

Poora comparison (runtime, compile, RAM, binary size, lines, safety,
ecosystem): `benchmarks/FULL-COMPARISON.md`. Tokens:
`benchmarks/TOKENS.md`. Size: `benchmarks/SIZE.md`. LLM:
`benchmarks/LLM-LINES.md`. Game: `benchmarks/GAME-LINES.md`.

## Built for agents too — fewer tokens

Scargox ke do chehre hain: humans ke liye plain English, agents ke
liye compact mode (sabse kam tokens). Same 4 tasks par measure kiya
(`benchmarks/TOKENS.md`, approx tokens = chars/4): Scargox compact
~107 tokens, Python ~186, Rust ~326 — matlab Python se ~43% kam,
Rust se ~67% kam. Sach ye bhi hai: chhote CLI one-liner me Python
abhi bhi jeet-ta hai, aur English mode compact se ~30-45% zyada
tokens leta hai (wo humans ke liye hai). Agents ke liye one-page
cheat sheet: `AGENTS.md` (~1,400 approx tokens, ek baar padho,
sahi Scargox likho). Error bhi token-cheap hai:
`./scargox check file.scargox --json`.

## Build your own LLM in Scargox

`examples/llm/tiny-llm.scargox` — asli 2-layer character transformer
(D=32, context 24, 19,164 params), manual backprop + Adam, f32
tensors, koi PyTorch nahi. Measure kiya: 300 steps training +
generation **0.73 second**, peak RAM **11 MB**, loss 3.37 → 0.34,
sample pehle noise (`vihan kaaaa...`), baad me
`vihan scargox banata hai. w website sundar hai...`

Sach baat: PyTorch me yehi model 58 lines hai, Scargox me 187 —
autograd/classes na hone se backprop haath se likhna padta hai
(`benchmarks/LLM-LINES.md`). Aur ChatGPT-scale ka matlab hai data +
GPU compute + infrastructure, jo koi language aadha nahi karti.
Ye tiny-model proof hai, ChatGPT nahi. Low-memory ka sach: tensor
Adam test (25M params) me Scargox 383 MB = Rust ke barabar, NumPy
604 MB se 37% kam — f32 storage + in-place ops + no GC ki wajah se.
f16/int8, gradient checkpointing, mmap data abhi roadmap hai.

## 3D game — 5 lines me

```rust
make a game called "Coin World"
add 24 trees
add 12 coins
add 5 houses
start the game
```

Built-in engine: software 3D renderer, humanoid character (walk
animation, jump), trees, houses, spinning coins, score HUD,
WASD/arrows + space, third-person camera. Display ho to X11 window,
na ho to headless frames + screenshot
(`SCARGOX_GAME_FRAMES=240 SCARGOX_GAME_SHOT=shot.ppm`).
Optimized renderer measure kiya: **127 fps** 960x540, 82 fps
1280x720 (pehle 64 fps tha). Wahi scene Rust me port karke
107 / 69 fps mila — Scargox ~19% aage, 3x nahi (FPS renderer-bound
hai, language-bound nahi; detail `benchmarks/GAME-LINES.md`).
Screenshot: `benchmarks/game-screenshot.png`.
Same scene C++/raylib me 87 lines, C#/Unity script 99 lines
(`benchmarks/GAME-LINES.md`).

Sach baat: character built-in low-poly hai — koi language Blender
se better sculpt nahi karti, art quality models/assets se aati hai.
GLTF/OBJ loading, textures, sound, physics abhi nahi hai.

## Playground, voice coding, error fix

- `./scargox playground` → http://localhost:8765 — browser editor
  (mobile-friendly), Run button, examples, mic button.
- Error aaye to exact jagah underline hoti hai, cursor seedha error
  line par jump karta hai, solution dikhta hai, aur safe fix ho to
  one-click "Apply fix" (jaise did-you-mean rename, missing end).
  Terminal me bhi aisa hi hai:

```
Oops! I don't know the variable 'scroe' yet
  --> program.scargox:2:7
  2 | print(scroe)
    |       ^^^^^
  Solution: Did you mean 'score'? Check the spelling.
```

- Voice coding AI nahi hai: aap khud code ke shabd bolte ho,
  symbols/quotes rule se apne aap lagte hain (deterministic).
  `./scargox voice "set score to ninety five print score" --run`
  Numbers shabd me bhi chalte hain (ninety five, one lakh).
  Playground mic Web Speech API use karta hai (Chrome/Edge).

## Size — chhota binary, chhota bundle

10,000 lines ka source har language me ~100-150 KB hota hai (2 GB
nahi, 1 KB bhi nahi — text text hai). Scargox ka asli fayda: same
kaam kam lines me, binary sirf 16 KB (Rust 1.9-4.5 MB), koi
interpreter ship nahi karna, aur `scargox pack` se compressed bundle
(tiny-llm 10,469 → 2,566 bytes, 25%). `--small` se binary aur chhota
(game 42,720 → 26,792 B). Detail: `benchmarks/SIZE.md`.

## All-rounder roadmap — aaj kya hai, aage kya plan hai

**Aaj sach me chalta hai:** plain English + easy + compact syntax,
functions, recursion, loops, fixed + dynamic lists/tensors (f32/f64),
ML core (matmul/attention/softmax/Adam) + tiny LLM, strings with
freeing, file/args/stdin, themed website (static files, cookies,
JSON API), 3D game engine, playground, voice dictation, pack
bundles, dev-mode safety checks, native tiny binary.

**Abhi NAHI hai (plan hai, claim nahi):**

- Structs/classes, generics, modules/import, closures, hash maps
- Function parameters me dynamic lists/tensors
- Website: HTTPS, websockets, database, multi-threaded
- Android APK, package manager, formatter, LSP
- Game: GLTF/OBJ model loading, textures, sound, physics, GPU
- AI: autograd, f16/bf16/int8 tensors, GPU training, mmap data
- Self-hosting (compiler khud Scargox me), TinyCC dev runner
- Formal proof/verification (Rattle jaisa)

## Honest limits (v5)

- Backend C hai: build machine par cc/gcc/clang chahiye.
  `-march=native` ki wajah se binary usi type ke CPU ke liye hai.
- **Safety:** bounds/overflow/div-zero/bad-shift/float-cast checks
  release mode me bhi ON hain — galti par friendly error, garbage
  ya crash nahi. Lekin Rust/Rattle jaisi compile-time safety /
  formal proof abhi nahi hai.
- Dynamic lists sirf numeric (f32/f64) hain. Strings bytes hain
  (`len` bytes deta hai, UTF-8 characters nahi).
- String memory main me free hoti hai; function ke andar baar-baar
  reassign karne par leak ho sakta hai.
- Top-level variables function ke andar nahi dikhte.
- English mode tay sentences hai, free-form English samajhne wala
  AI nahi hai. Voice mode bhi deterministic hai, AI nahi.
- Playground local machine par code chalata hai (127.0.0.1 only) —
  apne hi computer ke liye hai, public server par mat lagao.

## Credits

Compiler design advice ke liye **Claude (claude.ai website, Sonnet 5.5)**
ko credit: two-mode build (dev fast / release -O3), `--timings` per
phase, `-fwrapv` se C undefined-behaviour ko rokna, aur honest
benchmark methodology (cold/no-op/edit builds alag, medians, identical
outputs). Claude ne code nahi likha — compiler Muse ne likha aur test
kiya; ek reviewer agent ne bugs dhoondhe jo fix kiye gaye. ADK language
ka hissa nahi hai.

## Self-hosting — pakka niyam (Vihan, 2026-12-20)

**Scargox ka apna cloud storage/server nahi hoga.** Server ka kharcha
bahut padta hai, wo nahi karna. Jab koi app/website/Android app
banaye, wo **uske apne computer/phone par hi host hoga** — data
tumhare computer par, cloud par nahi, koi majboori wala cloud
account nahi. Isse security aur bharosa badhta hai kyunki user ka
data cloud par jata hi nahi.

- Website: 2 lines, `./scargox run site.scargox` — apni machine par
  live, data local file/SQLite me.
- Android app: data phone par (SharedPreferences), app me INTERNET
  permission hi nahi hai.
- Sach (limit chhupai nahi): ghar ke computer se duniya bhar ke
  liye website kholne me public address/domain chahiye aur machine
  on rakhni padti hai. Default raasta self-host hi rahega, cloud
  majboori nahi.
- Kamai ka model cloud bechna nahi hai: support, pro tools, course
  aur sponsorship wala raasta.

## Android app — 15 lines me poora app

`examples/android-app.scargox` (15 lines) se glassmorphism Android
app banta hai: 3 tabs (Home/Tasks/Settings), frosted glass cards,
task tick, form, toggles, button — sab data phone par local.

```sh
./scargox build examples/android-app.scargox -o scargox-life.apk
```

Andar ki takneek (sach): Scargox generator ek Kotlin Activity banata
hai aur free Android SDK tools (aapt2/kotlinc/d8/apksigner) se APK
pack karta hai. App Scargox code se banta hai; haath se dusri
language me likha app nahi hai. Wahi app haath se Kotlin me
~350-500 lines, Flutter me ~250-350 lines lagegi (andaaz).
Screenshot preview: `docs/android-app-preview.png`.

## Security

Compile-time checks (constant div-zero/overflow/bad shift, type,
undefined variable), release me bhi bounds/overflow/div-zero
checks friendly error ke saath, web server par traversal/header
injection/badi request/slow client ke guards — sab
`tests/security_test.py` (20 hamle) se verify. Rust/Rattle jaisi
formal proof/borrow checker guarantee abhi nahi hai — ye sach hai,
jhootha daava nahi. Policy: SECURITY.md.

## Open source

Taiyaari local par poori hai: dual **MIT + Apache-2.0** licence
(Rust jaisi), CONTRIBUTING.md, SECURITY.md, .gitignore.
**Publish Vihan ke "final" bolne par hoga** — usse pehle kuch
public nahi jayega (Vihan ki correction, 2026-12-20).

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
