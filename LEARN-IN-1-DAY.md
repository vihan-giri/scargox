# Scargox Seekho — Sirf 1 Din Me

Scargox Vihan ki apni language hai. Ye Rust jaisi hard nahi hai:
koi `fn main` likhne ki majboori nahi, koi semicolon (`;`) nahi,
koi type likhne ki tension nahi. Bas code likho, chalao.

**Ek sach baat pehle:** abhi Scargox ka compiler computer par chalta hai,
phone app abhi nahi bana hai. Agar tumhare paas sirf phone hai, to ye
tutorial padho, code khud likh ke socho output kya hoga, aur kisi
computer par chalwa ke check kar lo. Seekhna phone se bhi ho jayega.

Program chalane ka command (computer par):

```sh
cd scargox
./scargox run examples/easy/01-hello.scargox
```


> **Update 2026-12-29:** Scargox programming language by Vihan Labs — 903 libraries / 8733 functions, plain English intact
> (`set score to 95`, `print "Score is" and score` → `Score is 95`).
> Linux x86_64 full and proven; Windows x86_64 compiler host
> proven on real Windows (os-equal run #11, 2026-12-29, 1f0782d);
> macOS arm64 host built from the same self-hosted source, proof
> pending (Mac job got no runner, GitHub capacity),
> unsigned SmartScreen/Gatekeeper warnings, no Mac GUI yet, Mac
> web single-threaded. Vs Blood (measured 2026-12-27): ahead on
> lines, binary size, startup, compile and one-line check
> (57 ms vs 89 ms); behind on loop (~5%), web (91-95% sequential
> close-mode, rough parity concurrent), default-on safety, users
> (8,000+ stars vs ~1) and HTTPS serving (not implemented for
> Scargox-served sites).

Har lesson ke baad 2-3 chhoti practice hain. Jawab sabse neeche hain —
pehle khud try karna, phir jawab dekhna.

---

## Lesson 1 (30 minute): Hello, print

`print` matlab screen par dikhao. Har print nayi line par aata hai.

```rust
print("Hello, world!")
print("My name is Vihan")
```

Output:

```
Hello, world!
My name is Vihan
```

Text hamesha quotes me likhte hain: `"hello"` ya `'hello'`, dono chalega.
Number bina quotes ke: `print(42)`

**Practice:**
1. Apna naam print karo.
2. Teen line me apne baare me print karo (naam, sheher, pasandida game).

Example file: `examples/easy/01-hello.scargox`

---

## Lesson 2 (45 minute): Variables — naam wali dibbi

Variable matlab ek dibbi jisme value rakhi hai. `naam = value`, bas.

```rust
name = "Vihan"
age = 23
score = 95
print("Name:", name)
print("Score: " + score)
score = score + 5
print("New score:", score)
```

Output:

```
Name: Vihan
Score: 95
New score: 100
```

Dhyaan do:
- `score = score + 5` matlab purani value me 5 jod ke wapas rakh do.
- Text ke saath number jodna ho to `+` chalega: `"Score: " + score`
- Decimal number bhi chalega: `price = 99.5`
- Ek baar variable number bana, to usme text nahi daal sakte.
  `score = "hello"` par Scargox saaf error dega, line number ke saath.

**Practice:**
1. `a = 10` aur `b = 20` banao, dono ka total print karo.
2. Apni age ko 10 saal baad wali age me badal ke print karo:
   `"10 saal baad meri age hogi: " + ...`

Example file: `examples/easy/02-variables.scargox`

---

## Lesson 3 (45 minute): If — agar ye, to wo

```rust
marks = 82
if marks >= 90 {
    print("Grade A")
} elif marks >= 75 {
    print("Grade B")
} else {
    print("Try again")
}
```

Output: `Grade B`

- `>=` matlab "bada ya barabar", `>` bada, `<` chhota, `==` barabar hai kya.
- `elif` matlab "warna agar". `else` matlab "warna".
- Do shartein jodni hon to `and` / `or` use karo:

```rust
age = 23
if age >= 18 and age < 60 {
    print("Adult")
}
```

**Practice:**
1. `temperature = 35` rakho. 30 se zyada ho to "Garmi hai", warna "Mausam theek hai".
2. Number even hai ya odd? Hint: `n % 2 == 0` matlab 2 se divide karne par
   kuch nahi bacha, to even.

Example file: `examples/easy/03-if.scargox`

---

## Lesson 4 (1 ghanta): Loops — ek kaam baar-baar

```rust
for i in 1 to 10 {
    print("7 x", i, "=", 7 * i)
}
```

Ye 7 ka pahada (table) print karega, 1 se 10 tak — 10 bhi aayega.

```rust
total = 0
for n in 1 to 100 {
    total = total + n
}
print("Sum 1 to 100:", total)
```

Output: `Sum 1 to 100: 5050`

Sirf kuch baar dohrana hai to `repeat`:

```rust
repeat 3 times {
    print("Practice makes perfect")
}
```

Aur jab tak shart sach hai, tab tak chalana hai to `while`:

```rust
lives = 3
while lives > 0 {
    print("Lives:", lives)
    lives = lives - 1
}
print("Game over")
```

**Practice:**
1. 9 ka pahada print karo.
2. 1 se 50 tak ke numbers ka sum nikalo. (Jawab check karna: 1275)
3. `repeat` se apna naam 5 baar print karo.

Example file: `examples/easy/04-loops.scargox`

---

## Lesson 5 (45 minute): List — bahut saari values ek naam me

```rust
scores = [85, 92, 78, 95, 88]
print("Total students:", len(scores))
print("First score:", scores[0])
```

Output:

```
Total students: 5
First score: 85
```

Dhyaan do: counting **0 se shuru** hoti hai. Pehla item `scores[0]`,
dusra `scores[1]`.

Poori list par loop:

```rust
scores = [85, 92, 78, 95, 88]
total = 0
for score in scores {
    total = total + score
}
print("Total marks:", total)
```

Text ki list bhi banti hai:

```rust
friends = ["Aman", "Riya", "Kabir"]
for friend in friends {
    print("Hello", friend)
}
```

**Practice:**
1. Apne 4 doston ke naam ki list banao aur sabko hello bolo.
2. `[10, 20, 30, 40]` ka total loop se nikalo.

Example file: `examples/easy/05-list.scargox`

---

## Lesson 6 (1 ghanta): Function — apna helper

Jo kaam baar-baar karna hai, uska function bana lo. Type likhne ki
koi tension nahi.

```rust
fn add(a, b) {
    return a + b
}

fn greet(name) {
    return "Hello, " + name + "!"
}

print(add(10, 20))
print(greet("Vihan"))
```

Output:

```
30
Hello, Vihan!
```

- `fn` matlab function shuru. Bracket me wo cheezein jo function ko chahiye.
- `return` matlab jawab wapas do.
- Chhota function ho to last line hi jawab hai:
  `fn square(n) { n * n }`

**Practice:**
1. `fn double(n)` banao jo number ka double de.
2. `fn is_adult(age)` banao jo 18 ya zyada par `true`, warna `false` de.
   Phir `print(is_adult(23))` aur `print(is_adult(15))` chalao.

Example file: `examples/easy/06-function.scargox`

---

## Lesson 7 (45 minute): Chhota game + input

Random number ke liye `random_range(1, 101)` — 1 se 100 tak ka koi
bhi number (101 nahi aata).

```rust
seed_random(42)
secret = random_range(1, 101)
guesses = [50, 75, 67]
for guess in guesses {
    if guess < secret {
        print(guess, "is too small")
    } elif guess > secret {
        print(guess, "is too big")
    } else {
        print(guess, "is correct! You win")
    }
}
```

User se jawab lena ho to `ask`:

```rust
name = ask("Your name? ")
print("Hi " + name)
```

Number chahiye to `input_int()`:

```rust
write("Ek number likho: ")
n = input_int()
print("Uska double hai:", n * 2)
```

(`write` print jaisa hai, bas nayi line nahi deta — sawal ke liye perfect.)

**Practice:**
1. Game me guesses ki list badal ke dekho, output kaise badalta hai.
2. `ask` se dost ka naam poochho aur use hello bolo.

Example file: `examples/easy/07-game.scargox`

---

## Lesson 8 (30 minute): File me likhna, file se padhna

```rust
path = "/tmp/scargox_easy_note.txt"
ok = write_file(path, "Meri pehli Scargox file!\n")
print("File written:", ok)
print("File exists:", file_exists(path))
write(read_file(path))
```

- `write_file(path, text)` file banata hai, `true` deta hai agar ho gaya.
- `read_file(path)` file ka text wapas deta hai.
- `\n` matlab nayi line.

**Practice:**
1. Apne naam wali file banao aur padh ke dikhao.

Example file: `examples/easy/08-file.scargox`

---

## Lesson 9 (45 minute): Apni website banao

Scargox me website banana sabse mazedaar hai — sirf 7 lines:

```rust
name = "Vihan"
page("/", "<h1>Hello from Scargox</h1><p>Welcome to " + name + "'s website.</p>")
page("/about", "<h1>About</h1><p>This website is made in Scargox.</p>")
page("/hello", "<h1>Hello, {name|friend}!</h1>")
api("/api", '{"ok": true, "language": "Scargox"}')
not_found("<h1>404 - Page not found</h1>")
start(8080)
```

Chalao: `./scargox run examples/easy/09-website.scargox`
Phir browser me kholo: `http://localhost:8080/`
Band karna ho to terminal me Ctrl+C dabao.

- `page("/", "...")` — pehla page (home). `"/about"` dusra page.
- `<h1>` badi heading hai, `<p>` normal line. Ye HTML hai —
  website ki bhasha, thoda-thoda seekh jaoge.
- `{name|friend}` — address me `?name=Vihan` likho to "Hello, Vihan!",
  kuch na likho to "Hello, friend!". Try karo:
  `http://localhost:8080/hello?name=ApnaNaam`
- `api(...)` computer-to-computer jawab hai (JSON).
- Galat address kholo, jaise `/xyz` — tumhara 404 page dikhega.

**Practice:**
1. Home page par apna naam aur apne sheher ka naam likho.
2. Ek naya page banao: `page("/game", "<h1>My Game</h1>")`
3. `/hello` page par apne dost ka naam address me daal ke dekho.

Example file: `examples/easy/09-website.scargox`

---

## Lesson 10 (30 minute): Plain English me program

Ab tum bina symbols ke, seedha English sentences me likh sakte ho:

```rust
set name to "Vihan"
set score to 95
print "Score is" and score
if score is greater than 90 then
    print "Excellent" and name
otherwise
    print "Keep trying" and name
end
for each number from 1 to 5
    print number
end
```

Output:
```
Score is 95
Excellent Vihan
1
2
3
4
5
```

Yaad rakhne wale sentences: `set ... to ...`, `add ... to ...`,
`print ... and ...`, `if ... is greater than ... then ... end`,
`repeat 3 times ... end`, `for each number from 1 to 10 ... end`.
Website bhi English me banti hai:

```rust
make a page at home with heading "Hello from Scargox"
start website on port 8080
```

Practice:
1. English me apna naam aur age set karke print karo.
2. 1 se 10 tak ka total English loop se nikalo.
3. Ek page banao jisme tumhare game ka naam heading me ho.

Sach baat: ye tay English sentences hi chalte hain, koi bhi random
English line nahi chalegi — galti par Scargox hint ke saath error dega.


## Din ke aakhir me tumhe ye aana chahiye

- `print` se kuch bhi dikhana
- Variable banana aur badalna
- `if / elif / else` se faisla lena
- `for ... to`, `repeat`, `while` se loop chalana
- List banana, loop se total/best nikalna
- Apna function banana
- Random number, user se input, file likhna-padhna
- Apni chhoti website banana (`page`, `api`, `start`)

Yehi cheezein har bade program ki neev hain — game ho, app ho ya website.
Aage ke kadam (graphics, Android) abhi Scargox me ban rahe hain,
README me roadmap saaf likha hai ki kya hai aur kya abhi nahi hai.

**Galti ho to ghabrana mat.** Scargox error me line number aur fix ka
hint deta hai, jaise:

```
Oops! I don't know the variable 'scroe' yet
  --> program.scargox:3
  Hint: Did you mean 'score'? Check the spelling.
```

---

## Practice ke jawab

Lesson 1:
```rust
print("Vihan")
print("Delhi")
print("GTA")
```

Lesson 2:
```rust
a = 10
b = 20
print(a + b)
age = 23
print("10 saal baad meri age hogi: " + (age + 10))
```

Lesson 3:
```rust
temperature = 35
if temperature > 30 {
    print("Garmi hai")
} else {
    print("Mausam theek hai")
}

n = 7
if n % 2 == 0 {
    print("Even")
} else {
    print("Odd")
}
```

Lesson 4:
```rust
for i in 1 to 10 {
    print("9 x", i, "=", 9 * i)
}

total = 0
for n in 1 to 50 {
    total = total + n
}
print(total)

repeat 5 times {
    print("Vihan")
}
```

Lesson 5:
```rust
friends = ["Aman", "Riya", "Kabir", "Sana"]
for friend in friends {
    print("Hello", friend)
}

numbers = [10, 20, 30, 40]
total = 0
for n in numbers {
    total = total + n
}
print(total)
```

Lesson 6:
```rust
fn double(n) {
    return n * 2
}
print(double(21))

fn is_adult(age) {
    return age >= 18
}
print(is_adult(23))
print(is_adult(15))
```

Lesson 7:
```rust
name = ask("Dost ka naam? ")
print("Hello " + name)
```

Lesson 9: website ke liye examples/easy/09-website.scargox dekho.

Lesson 10:
```rust
set name to "Vihan"
set age to 23
print name and age
set total to 0
for each number from 1 to 10
    add number to total
end
print total
make a page at home with heading "Neon Harbor City"
start website on port 8080
```

Lesson 8:
```rust
path = "/tmp/meri_file.txt"
write_file(path, "Vihan\n")
write(read_file(path))
```

## Lesson 11 — Big lists (tensors) aur website theme

```rust
set weights to fill32 with size 1000000 and value 0.5
print sum of weights
use the modern dark theme
make a page at home with heading "Hello" and text "Welcome"
start website on port 8080
```

`fill32` matlab 10 lakh numbers ki badi list, ek line me. Theme wali
line website ko professional bana deti hai — CSS likhne ki zaroorat
nahi.

## Lesson 12 — 3D game, voice, playground

```rust
make a game called "Coin World"
add 24 trees
add 12 coins
add 5 houses
start the game
```

WASD se character chalao, space se jump, coins collect karo.
Bolke code likhna ho to terminal me:
`./scargox voice "set score to ninety five print score" --run`
Browser me likhna ho to `./scargox playground` chalao aur
http://localhost:8765 kholo — error aaye to exact jagah underline
hogi aur fix bhi dikhega.
