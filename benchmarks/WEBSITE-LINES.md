# Website banane me kitni lines? Cargox vs Python vs Rust

Same website teeno me: home page (variable se naam), about page,
`/hello?name=Vihan` dynamic page (naam na do to "friend"), `/api` JSON
jawab, apna 404 page, port 8080 par start.

Counting rule: sirf code wali lines (khaali lines aur comments nahi gine).
Kisi language ka code jaan-boojh kar lamba nahi kiya gaya — teeno
idiomatic, chhote se chhota normal style me likhe hain.

| Language | Code lines | File |
|---|---:|---|
| **Cargox** | **7** | `examples/easy/09-website.cargox` |
| Python (Flask) | 26 | `benchmarks/website-python.py` |
| Rust (axum) | 51 | `benchmarks/website-rust.rs` |

Matlab Cargox Python se lagbhag **3.7x kam lines** aur Rust se lagbhag
**7.3x kam lines** me wahi website banata hai. Vihan ki demand thi
"aadhi lines" — ye usse bhi kam hai.

## Cargox (7 code lines)

```rust
name = "Vihan"
page("/", "<h1>Hello from Cargox</h1><p>Welcome to " + name + "'s website.</p><p><a href='/about'>About</a> | <a href='/hello?name=Vihan'>Say hello</a></p>")
page("/about", "<h1>About</h1><p>This website is made in Cargox, Vihan's own language.</p>")
page("/hello", "<h1>Hello, {name|friend}!</h1><p>Change the name in the address: /hello?name=YourName</p>")
api("/api", '{"ok": true, "language": "Cargox"}')
not_found("<h1>404 - Page not found</h1><p><a href='/'>Go home</a></p>")
start(8080)
```

Koi import nahi, koi framework install nahi, koi type nahi.
`{name|friend}` ka matlab: address me `?name=Vihan` aaya to wo naam,
nahi aaya to "friend". Form se bheja gaya naam bhi yahi se aata hai
(POST form bhi chalta hai).

## Sach baatein (fair comparison ke liye)

- Python wala Flask version is machine par **chalaya nahi gaya** —
  Flask installed nahi hai. Sirf code lines gini gayi hain. Flask
  Python ki sabse chhoti mashhoor web library hai, isliye Python ko
  uska best case diya gaya hai.
- Rust wala axum version bhi sirf lines ke liye likha hai, compile
  nahi kiya. Uske alawa `Cargo.toml` me axum/tokio/serde dependencies
  ki kuch aur lines lagengi, wo upar wale 51 me **nahi** gini gayi —
  matlab Rust ka asal total isse zyada hai.
- Bina framework ke (sirf standard library se) Rust ya Python me HTTP
  server likhna isse kahin lamba hota hai — socket, request parse,
  headers, sab haath se. Cargox me ye sab language ke andar built-in
  hai, isiliye lines itni kam hain.
- Cargox website abhi chhoti websites ke liye hai: ek ke baad ek
  request (single-threaded), HTTP only (HTTPS nahi), websockets,
  sessions, database, static file serving abhi nahi hai. Badi
  production website ke liye Flask/axum abhi zyada mature hain.

## Update 2026-12-20: poori premium site ab 2 lines

Claude aur ChatGPT ko Cargox dekar website banwayi gayi: Claude ne
**338 lines**, ChatGPT ne **453 lines** haath se likhe. Isiliye
generator banaya gaya — wahi (balki saaf) premium multi-page site
ab **2 lines** me banti hai:

```rust
website("Cargox", "Code without limits — the beginner-friendly language that makes coding feel natural")
start(8080)
```

| Kaun / kaise | Lines | File |
|---|---:|---|
| **Cargox generator** | **2** | `examples/two-line-website.cargox` |
| Claude haath se Cargox me | 338 | `examples/claude-website.cargox` |
| ChatGPT haath se Cargox me | 453 | `examples/chatgpt-website.cargox` |

Generator home/features/about/contact->thanks/API docs + 4 JSON
APIs/custom 404/nav/footer auto banata hai (curl se verify,
screenshot `benchmarks/two-line-website-screenshot.png`).
Customize: `feature(...)`, `theme(...)`, `page(...)` add/replace —
2 lines se shuru karke sirf custom hissa jodo. Badi/custom site ke
liye poora custom code ab bhi likh sakte ho. Generated copy
generic hai (naam/tagline se); apna khaas content chahiye to wo
lines likhni padengi — ye sach hai.
