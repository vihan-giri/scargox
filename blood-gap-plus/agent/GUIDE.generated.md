# Scargox guide — one screen (generated, verified)

Generated from the real tree: 903 library files, 8733 library functions, 178 documented builtins. Source hash 1e59a275c6b6… — regenerate with `python3 blood-gap-plus/agent/agent_index.py guide`.

Run `./scargox run f.scargox` · Build `./scargox build f.scargox -o f` · Check `./scargox check f.scargox --json` · Libs `./scargox libs`

Every snippet below is extracted and run/checked by `agent_index.py verify` against the real compiler.

```scargox-run
x = 95
print("Score", x)
if x > 90 { print("A") } else { print("B") }
```

```scargox-run
fn add(a, b) { return a + b }
print(add(20, 22))
```

```scargox-run
import "math"
print(clamp(15, 0, 10))
print(gcd(48, 36))
```

```scargox-run
record User { name: str, score }
u = User("Ada", 42)
print(u.name, u.score)
```

```scargox-run
total = 0
for i in 1 to 10 { total += i }
print(total)
```

```scargox-check
website("Scargox", "Code without limits")
start(8080)
```

Example signature from the index: `gcd(a, b) -> i64` (libraries/math.scargox:7, import "math")

Largest libraries: data (18), plumbing (18), banking (17), drones (17), battery (16). Search signatures instead of reading sources: `agent_index.py search <word>`, `agent_index.py show <fn>`.

Limits (honest): no classes/generics/closures; dynamic lists numeric only; top-level vars not visible in functions; no wasm target, no LSP, no GPU UI, server TLS not yet (HTTPS client exists); Windows/macOS are subsets. Programs run on the user's machine, no cloud.
