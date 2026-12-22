# Cargox benchmark results

- Machine: x86_64, 4 CPUs, Linux 7.0.0-58-generic
- cc: cc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
- gcc: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
- clang: Ubuntu clang version 23.1.8 (++20261201074025+07d1eed783f3-1~exp1~20261201194036.104)
- rustc: NOT INSTALLED
- python3: Python 3.12.3

## Runtime — fib(38) + 300M xorshift loop (median of 5 runs)

- Rust: rustc not installed on this machine, so NO Rust runtime number is claimed. bench.rs is ready to run where rustc exists.

- Cargox (via cc -O3 -march=native): median 1.059s, best 1.051s
- C (gcc -O3 -march=native): median 1.058s, best 1.045s
- C (clang -O3 -march=native): median 1.164s, best 1.148s
- All native outputs identical: YES (['39088169', '153448325775', '-7315073438575712776'])

Python (smaller workload: fib(30) + 20M loop, 1 run):
- Python: 14.498s, output ['832040', '10229041139', '4498239642746162994']

## Compile time — edit-to-binary (median of 7 builds)

- Cargox build hello.cargox (release -O3): first 169 ms, median 160 ms, best 146 ms
- Cargox build hello.cargox (--fast -O1): first 140 ms, median 146 ms, best 143 ms
- Cargox build bench.cargox (release -O3): first 243 ms, median 202 ms, best 192 ms
- Cargox build bench.cargox (--fast -O1): first 154 ms, median 148 ms, best 143 ms
- gcc alone on bench.c (-O3): first 107 ms, median 109 ms, best 106 ms
- Cargox build hello.cargox (CACHED, unchanged source): median 66 ms, best 65 ms

Notes: Rattle (Anthropic) was NOT run for these numbers; no claim about beating Rattle is made. Cargox v1 has no formal proof/verification. Runtime parity with C is expected: the backend IS C compiled -O3 with no bounds checks or runtime.
