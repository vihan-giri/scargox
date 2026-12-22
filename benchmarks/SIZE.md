# Size — source, binary, packed bundle (measured 2026-12-20)

Honest framing: 10,000 lines of source is ~100-150 KB in ANY
language — not 2 GB, and not 1 KB either. Text is text. Cargox's
real advantages: fewer lines for the same work, tiny native
binary, no interpreter/runtime to ship, compressed bundles.

## 10,000-line equivalent program (x=x+1 unrolled, same output)
| | Cargox | Python | Rust |
|---|---:|---:|---:|
| Source | 99,975 B | 99,975 B | 150,001 B |
| Source gzip | 256 B | 256 B | 395 B |
| Binary | 16,016 B | none (needs interpreter) | 4,492,928 B |
| Binary stripped | 14,472 B | — | 337,616 B |
| Binary gzip | 2,263 B | — | 1,137,838 B |

## --small mode (-Os + strip)
| Program | Release | --small |
|---|---:|---:|
| hello | 16,016 B | 14,472 B |
| themed website | 30,416 B | 22,664 B |
| 3D game | 42,720 B | 26,792 B |
| tiny LLM | 53,864 B | 26,768 B |

## Packed bundles: `cargox pack file.cargox` -> file.cargoxz
zlib-compressed source; `cargox run file.cargoxz` executes directly.
| File | Source | Packed | Ratio |
|---|---:|---:|---:|
| tiny-llm.cargox | 10,469 B | 2,566 B | 25% |
| 10-english.cargox | 433 B | 238 B | 55% |
| 12-beautiful-website.cargox | 444 B | 256 B | 58% |
| 09-website.cargox | 570 B | 343 B | 60% |
| 13-game.cargox | 86 B | 90 B | 105% (too tiny to compress) |

Limits: packed bundle still needs the Cargox compiler + cc on the
machine that runs it (it compiles on first run). The standalone
binary needs nothing.
