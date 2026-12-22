# Tiny LLM in Cargox — proof and honest line count

`examples/llm/tiny-llm.cargox`: real 2-layer character transformer
(D=32, context 24, 2 heads, vocab 28, 19,164 params), manual
backprop + Adam, f32 tensors, trained from scratch on ~1 KB of
Roman Hindi/English text embedded in the file.

Measured (2026-12-20, this machine):
- 300 steps, batch 8: **0.73 s** total including generation
- Peak RAM: **11 MB**; binary 53,864 B (26,768 B with --small)
- Loss: step 1 = 3.374 → 50 = 1.157 → 100 = 0.690 → 200 = 0.315
  → 300 = 0.343
- Sample before: `vihan kaaaaaaaaaaaaaaykkkkkk...` (noise)
- Sample after: `vihan cargox banata hai. w website sundar hai.
  vihan cargox banata hai...` (learned words/sentences)

Line count, same model (`benchmarks/llm-pytorch.py`, counted only —
PyTorch is not installed here, so it was not run):
| | Lines | Chars |
|---|---:|---:|
| Cargox | 187 | 10,469 |
| Python+PyTorch | 58 | 2,444 |

Honest verdict: PyTorch needs ~3x fewer lines for model definition
because autograd + nn.Module do the backward pass and parameter
bookkeeping. Cargox has no autograd/classes yet, so backprop is
written out. What Cargox gives back: no PyTorch install (GBs), 11 MB
RAM, 54 KB standalone binary, native speed, f32 in-place training.

Scale honesty: an LLM's core model code is small (nanoGPT is a few
hundred lines). ChatGPT-scale is data + GPU compute + infrastructure,
which no language halves. This is a tiny-model proof, not ChatGPT.
