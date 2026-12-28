# Scargox guide — one screen (future `scargox guide`)
Run `./scargox run f.scargox` · Build `./scargox build f.scargox -o f` ·
Check `./scargox check f.scargox --json` · Libs `./scargox libs`
Syntax: `x=95` `print("Hi",x)` `if x>90 { } elif { } else { }`
`for i in 0..10 {}` `for i in 1 to 10 {}` `fn add(a,b){ return a+b }`
English: `set score to 95` / `print "Score" and score` / `if … then … end`
Website 2 lines: `website("Name","tagline")` + `start(8080)`
Game 5 lines: `game("T") trees(24) coins(12) houses(5) play()`
Android 10–15 lines: app()/tab()/card()/make_app(), build `-o app.apk`
LLM 3 lines: `model=llm(text)` `train(model,300)` `generate(model,"hi ")`
Builtins: print ask input read save upper lower trim len sqrt pow
random_range seed_random time_ms https_get db_open json_parse env exit
Errors: friendly line:col + underline + fix; `--json` for agents.
Limits: no classes/generics/closures/wasm/LSP/GPU-UI/server-TLS yet.
