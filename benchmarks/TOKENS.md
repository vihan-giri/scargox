# Token comparison — Cargox compact vs English vs Python vs Rust

Same 4 tasks, idiomatic minimal code (`benchmarks/tokens/`).
Approximate tokens = chars/4 (no offline tokenizer available;
tiktoken not installed). English mode is for humans and costs MORE
tokens — that is the honest trade; agents should write compact.

| Task | Cargox compact | Cargox English | Python | Rust |
|---|---:|---:|---:|---:|
| Website | 141 ch / ~35 tok | 206 / ~52 | 277 / ~69 (Flask) | 472 / ~118 (axum) |
| File tool | 87 / ~22 | 100 / ~25 | 103 / ~26 | 225 / ~56 |
| Tensor Adam | 129 / ~32 | — | 318 / ~80 (NumPy) | 468 / ~117 |
| CLI sum | 69 / ~17 | 85 / ~21 | 46 / ~12 | 138 / ~34 |
| **Total** | **426 / ~107** | — | **744 / ~186** | **1303 / ~326** |

Verdict: Cargox compact uses ~43% fewer tokens than Python and
~67% fewer than Rust across these tasks — but Python wins the tiny
CLI task (46 vs 69 chars). English mode costs ~30-45% more than
compact on the same task. Agent cheat sheet: `AGENTS.md`
(5,611 chars, ~1,400 approx tokens to read once).
