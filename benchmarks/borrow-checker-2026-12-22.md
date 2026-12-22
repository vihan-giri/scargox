# Borrow/ownership checker — 2026-12-22

Stage added to `selfhost/validate.cargox` (`val_safety`, after
normal validation, so existing error order/wording is unchanged).
Design rule from Vihan: beginner code stays exactly as easy —
**no new syntax, no lifetime annotations, plain-English mode
unaffected**. The checker tracks alias groups itself and only
rejects programs that are *definitely* wrong under Cargox's
actual semantics: fixed/big lists, `array_new`, dict and llm
handles alias one shared object; records and scalars copy;
strings are immutable; the arena never frees, so there is no
use-after-free to check — the real hazards are aliasing,
mutation-while-reading, and use-after-invalidate.

## What it now proves (compile time, friendly error + solution)

On top of the 2026-12-21 definite-error pass (known index /
arithmetic / size errors, mutate-while-iterate):

1. **Alias-group size ownership.** Every name for one object
   shares one known size; push/pop/clear/resize/compound through
   any alias updates all of them. `w=zeros32(2); b=w; pop(b);
   print(w[1])` is now a compile error (was a runtime error).
   Branch/loop bodies still merge as "touched → unknown", and a
   size-changing call nested in another mutator's arguments
   (`push(w, pop(w))`) forgets the size instead of guessing.
2. **Same handle changed + read in one call.** Builtins with a
   changed argument (`matmul/matmul_at/matmul_bt/embed/
   embed_grad` out, `adam` w/m/v, `attention` out/probs,
   `attention_grad` dq/dk/dv, `add_bias/bias_grad/relu_grad`
   first arg) reject the same object — same name or proven
   alias — in a changed slot and any other slot.
   `matmul(a, a, b)` provably returned zeros before; now it is
   rejected with "give matmul a separate list for the part it
   changes". User functions likewise: `f(d, d)` is rejected when
   `f` changes one of those parameters and reads or also
   changes the other (interprocedural, depth-capped, including
   `set_key`/tensor mutators/index- and field-writes).
3. **Use-after-close / double-close** of a tcp handle — the
   double-free equivalent here, since the closed number can be
   reused by the system for a different connection. Reassigning
   (reopening) resets it; a conditional close merges as unknown.
4. **Precision fix:** rebinding a *different* alias name inside
   a for-each loop is allowed (it cannot move the list under
   the loop); rebinding the iterated name itself and any size
   change through any alias stay rejected.

Deliberately still allowed (defined behaviour, would be false
positives to reject): element writes while iterating
(`w[0]=9`, `relu(w)`), `copy_to(x,x)` (identity), `add_to(x,x)`
(doubling), read-read sharing (`dot(a,a)`, tied attention
q/k/v), record copies, same scalar passed twice, defined-safe
defaults (`array_get_*` outside = 0, pop-empty = 0).

## What it still does NOT prove vs Rust

Not Rust-equal, stated plainly: no lifetimes or moves (nothing
to annotate — handles are arena values), no thread-safety /
data-race proof, no loop-carried or whole-program
interprocedural proof (unknown aliasing through parameters or
call results is forgotten, never guessed), no formal proof.
Memory safety still also rests on no raw pointers + the arena +
runtime bounds/overflow checks. The gap vs Rust narrowed; it
did not close.

## Tests

`tests/safety_test.py`: **58 → 84 passed, 0 failed**
(12 new rejections, 14 new accept-cases proving no
over-rejection, including plain-English mode and the 2-line
website / 5-line game / LLM / Android examples). Zero false
positives on the suite, examples, libraries and the compiler
source itself (bootstrap gen1=gen2=gen3 byte-identical).
