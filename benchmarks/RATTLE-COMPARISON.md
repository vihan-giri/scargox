# Cargox vs Rattle (Anthropic) — 2026-12-20

## Rattle install karke benchmark kyun nahi hua (proof ke saath)

Rattle official repo: https://github.com/anthropics/rattle
(commit 3237c14, created 2026-12-17, Apache-2.0, **0 releases** —
koi prebuilt binary download nahi hai).

Official README ke requirements (rattle/README.md, "Getting started"
+ "Building from source"):

- x86-64 Linux with AVX2, **16 GiB memory**, ~10 GB disk, gcc, Bazelisk
- Compiler source se bootstrap: **4-6 hours on 12 cores, 32 GiB memory**,
  rustup + Bash 4.4+ + GNU coreutils 8.31+ chahiye
- Pehla logic/stdlib build hi ~5 minutes on 12 cores
- "Research preview. Not maintained and not accepting contributions."
- "Rattle is not security audited... should not be used for
  deployment or verification of untrusted or malicious code."
- Known holes hain; production use ke liye mana kiya gaya hai.
- Sirf x86-64 Linux (no glibc), package registry nahi hai.

Is machine ki haalat (naapi hui, 2026-12-20): x86_64 + AVX2 hai,
lekin **4 vCPU, kul 7.8 GiB RAM** (free ~0.2-0.4 GiB). Bootstrap ko
32 GiB aur 12 cores par 4-6 ghante chahiye — is VM par Rattle
install/bootstrap mumkin nahi hai. Isliye **Rattle ka koi number
hamara naapa hua nahi hai**; neeche wale Rattle numbers unke
official daave (aims) hain, clearly labelled.

## Comparison — Cargox (naapa hua) vs Rattle (official daava)

| Cheez | Cargox (is machine par naapa) | Rattle (official daava, NAAPA NAHI) |
|---|---|---|
| Install | Python + cc, seconds; binary 6.4 KB hello | Source bootstrap 4-6 h, 32 GiB, 12 cores; 0 releases |
| Edit-to-binary | Cold edit hello ~86 ms; no-op rebuild ~9 ms | Aim: <100 ms incremental; debug builds Rust se 10x tez (aim) |
| Runtime | fib38+300M ~1034 ms (Rust 1158); Adam f32 ~136-148 ms | Verified O3 backend "competitive with LLVM O3" (daava); zlib ~1.5x libdeflate (preliminary, unka benchmark) |
| Safety/proof | Release me bounds/div-zero/overflow/shift checks, friendly error; formal proof NAHI | Contracts (requires/ensures) + AnTT proof assistant, end-to-end verification executable bytes tak, memory safety by default — **is cheez me Rattle sabse aage hai, Cargox peeche hai** |
| Ease/lines | ~90% plain English, website 2 lines, game 5 lines, LLM 3-4 lines; beginner 1 din | Rust-like syntax + contracts/proofs likhne padte hain; beginner ke liye nahi |
| Tokens (agents) | ~97 tok (4 tasks) vs Rust ~315 | Rust jaisa + proof annotations = zyada tokens (andaaz, naapa nahi) |
| Targets | Linux native binary (cc jahan ho) | Sirf x86-64 Linux, no glibc |
| Ecosystem | 11 libraries/62 functions, zero-install | Stdlib incomplete (khud kaha), koi package registry nahi |
| Status | Vihan ki language, 103 tests pass | Research preview, not maintained, known holes |

## Sach-sach verdict

- **Proof/safety me Rattle jeet-ta hai, bada jeet-ta hai.** Cargox ke
  runtime checks friendly errors dete hain, lekin formal proof,
  borrow checker aur verified backend ke barabar nahi hain. Ye
  daava kabhi mat karo.
- **Ease, lines, tokens, install, edit-to-binary (naapa hua) me
  Cargox aage hai** — 2-line website, 5-line game, English mode
  Rattle me hai hi nahi; Rattle ko is machine par chalana hi
  mumkin nahi.
- Runtime me seedha comparison mumkin nahi (Rattle chala hi nahi);
  unka backend LLVM O3 competitive hone ka daava hai, Cargox ka
  backend gcc -O3 hai — dono native class ke hain, 10x fark ka
  koi saboot nahi hai kisi taraf.
- Rattle ka <100 ms edit-to-binary **aim** hai; Cargox ka ~86 ms
  cold / ~9 ms no-op **naapa hua** hai is chhoti VM par.
