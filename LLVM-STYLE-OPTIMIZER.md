# Cargox optimizer — LLVM ideas, rewritten in Cargox, better for Cargox

Order (Vihan, 2026-12-20 21:45 IST): research how LLVM (Rust's
backend) was built / how it works, understand it, and rewrite the
same ideas in Cargox's own code language — but better.

No LLVM source code is copied. Everything here is original Cargox
code inspired by well-known, documented compiler concepts.

## What LLVM is (official sources)

- LLVM IR is an SSA-based representation: register values are
  assigned once, phi nodes merge values at control-flow joins,
  memory objects are explicitly loaded/stored, and a function is
  a list of basic blocks forming a CFG.
  https://releases.llvm.org/2.0/docs/LangRef.html
  https://releases.llvm.org/16.0.0/docs/LoopTerminology.html
- Frontends may emit allocas + loads/stores for mutable variables;
  the mem2reg pass promotes them to SSA registers and inserts
  phi nodes (Kaleidoscope tutorial, mutable variables / SSA
  construction).
  https://releases.llvm.org/20.1.0/docs/tutorial/MyFirstLanguageFrontend/LangImpl07.html
- Optimization is a pipeline of analysis passes (compute facts:
  dominators, loop info, alias analysis, scalar evolution) and
  transform passes (rewrite IR using those facts): instcombine,
  simplifycfg, GVN, LICM, SCCP, inlining, DCE/ADCE, tail-call
  elimination, loop simplification/rotation/unrolling, SROA.
  https://llvm.org/docs/Passes.html
  https://releases.llvm.org/11.0.1/docs/Passes.html
- Code generation: instruction selection (SelectionDAG / GlobalISel)
  -> scheduling -> SSA machine optimizations/peephole -> register
  allocation (greedy allocator with live-range splitting is the
  optimizing default; linear scan / fast allocators exist) ->
  prologue/epilogue insertion.
  https://releases.llvm.org/18.1.1/docs/CodeGenerator.html
  https://lists.llvm.org/pipermail/llvm-dev/2011-April/039829.html

LLVM is decades of work by thousands of people, millions of lines,
many targets. Cargox does not beat that everywhere and must never
claim to. See "better" below for the honest, measurable meaning.

## LLVM idea -> Cargox equivalent

| LLVM | Cargox (this work) | Status |
|---|---|---|
| SSA IR + phi nodes | AST is already a tree of single-use expression values; mutable locals are the only non-SSA part. Instead of building a second IR, locals are promoted straight to callee-saved registers (mem2reg equivalent for this backend). | done (regalloc) |
| mem2reg / SROA | First 5 locals/params of a function live in rbx/r12-r15, pushed/popped once in prologue/epilogue; no load/store per use. Records/dicts stay heap values (SROA not done). | done |
| Analysis vs transform passes | `selfhost/optimizer.cargox` is the transform pipeline over the AST; analyses are small scans (purity, node count, var collection, inline eligibility). | done |
| instcombine | Constant folding (int/bool/string, float comparisons), algebraic identities only where type/error semantics are provably identical. Div-by-zero, overflow and bad shifts are NOT folded: the friendly runtime error must stay byte-identical. | done |
| SCCP | Literal-condition branch folding, only when the removed branch cannot contain a compile-time error (unknown var etc.), so error behaviour never changes. | done (safe subset) |
| simplifycfg | Dead `if`/`while` with literal condition becomes the taken block / empty block (same safety rule). Condition fusion cmp+jcc already existed in `nt_cond_jump`. | done (safe subset) |
| DCE / ADCE | Pure literal expression statements removed; dead-runtime elimination already existed (hello 928B-1.2KB). Full ADCE needs liveness analysis — not yet. | partial |
| Inlining | Small single-expression functions (<=20 nodes, no user-fn calls inside, all vars are params/consts) inlined at the call site with argument evaluation order and type conversion preserved. This inlines compiler helpers like `gi`/`gs`/`node_tag` in the native-built compiler. | done |
| Tail-call elimination | `return f(args)` to a user function becomes argument setup + frame teardown + `jmp f`. | done |
| GVN / CSE | Not yet: needs value numbering over the AST with side-effect ordering. Leaf-RHS fast paths already avoid most push/pop redundancy. | next |
| LICM / loop opts | Not yet as a transform; register-resident loop variables + fused compare/jump remove the main per-iteration memory traffic. Hoisting pure invariant expressions is next. | next |
| Instruction selection | Direct AST->x86_64 selection with leaf/immediate fast paths (instcombine-style) already existed; extended with register operands. | done |
| Register allocation (greedy/linear scan) | Simple, fast allocator: pre-scan collects locals in source order (params first), first 5 get callee-saved registers. No live-range splitting/spilling analysis yet — the rest stay in stack slots, which is the spill. Compile-time cost is one linear scan. | done (v1) |
| Scheduling / peephole | Mov reg,reg eliminated; compare-with-0 via test where flags allow; no reordering scheduler (out-of-order CPUs hide most of it at this scale). | partial |
| Dead-runtime elimination | Already present (`nx_dead_runtime_eliminate`): only reachable runtime routines are emitted. | done earlier |

## What "better than LLVM" honestly means for Cargox

Measured axes where Cargox already wins or aims to win:

1. Compile speed: native build is ~5-20x faster than the C path
   (cc -O3, which is GCC, not LLVM) on hello/fib/loop; LLVM-based
   rustc release builds are slower still (seconds). The optimizer
   must stay near-linear and cheap or it destroys this win.
2. Binary size: hello native ~1.2KB vs C 6.4KB vs Rust ~300KB+.
   No runtime, no libc, dead-runtime elimination.
3. Install size / simplicity: the whole optimizer is a few hundred
   lines of readable Cargox, not millions of lines of C++. A beginner
   can read it in a day — that is a Cargox design rule.
4. Errors: friendly messages with line + solution stay identical;
   LLVM has no equivalent beginner layer.
5. Few lines / tokens to use: 2-line website, 5-line game etc.
   are untouched by the optimizer.

Runtime target is parity or a few percent ahead of C/Rust by
measurement on the same workload — never a fake 2-3x claim.
LLVM/GCC still win on: vectorization, aggressive loop transforms,
alias analysis, LTO, PGO, many targets, formal correctness proofs.
Those are listed as remaining work, not hidden.

## Safety gate (Vihan's no-error rule)

- Optimizer is additive and gated: `CARGOX_NO_OPT=1` disables
  AST optimization, register allocation, inlining and tail calls,
  restoring the previous native codegen exactly. The C backend
  fallback is untouched (optimizer runs only in the native path,
  so generated-C identity vs Python cannot change).
- No transform may change stdout/stderr/exit code, friendly error
  text, evaluation order, or overflow/div-zero/index checks.
- Gates before claiming: full suite, security, differential/fuzz,
  native differential, bootstrap byte-identical, before/after
  benchmarks (median of repeats).

## Results

See NATIVE-BACKEND.md "LLVM-style optimizer" update for the
measured before/after numbers of this round.

Status 2026-12-20 late evening: implemented and gated as above
(constant folding, DCE/SCCP subset, register allocation,
inlining, tail calls, loop rotation, lazy arena). Startup
0.52-0.54 ms native vs Rust 1.47 ms; native build ~6-12 ms vs
C backend ~86-121 ms; fib/loop native still behind C backend
(fib ~4.0-4.7 vs ~2.2-3.9 ms, loop ~11-13 vs ~6.9-7.6 ms,
shared-machine medians). Next passes in measured-pain order:
range-proof overflow-check elision, GVN/CSE, LICM, rope
strings (design in RUST-SCOREBOARD.md), live-range splitting.
Full scoreboard, remaining gaps and Windows stage plan:
RUST-SCOREBOARD.md.
