# Scargox GPU UI prototype (WebGL2 + WebGPU)

A real interactive UI rendered through GPU APIs — no DOM widgets:

- **`index.html`** — main UI drawn entirely with **WebGL2**: SDF
  rounded-rect shader for shapes + glyph-atlas texture for text, 2 draw
  calls/frame. Counter buttons, toggle, draggable slider, hover/press
  states, animated accent orbs, live frame/fps + renderer footer.
  Also contains a WebGPU panel (auto-started; `?nogpu` disables it).
- **`webgpu.html`** — standalone **WebGPU** proof: WGSL render pipeline
  (animated orb) with an offscreen render whose pixels are copied back
  to the CPU and verified.
- **`run_gpu_ui.mjs`** — drives headless Chrome over CDP with **real
  mouse input** (`Input.dispatchMouseEvent`): hovers/clicks/drags,
  asserts state changes and GPU `readPixels` colors, saves screenshots
  and `proof/results.json`.
- **`test_gpu_ui.py`** — runs the driver and verifies proof artifacts.

```sh
node run_gpu_ui.mjs      # or: python3 test_gpu_ui.py
# open index.html / webgpu.html in any modern browser to play with it
```

## Proof (proof/results.json, proof/gpu-ui.png, proof/webgpu.png)

- Renderer: `ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero)),
  SwiftShader driver)`, WebGL 2.0 — context live, not lost.
- Real mouse: counter +3 −1 = **2**, toggle **ON**, slider dragged to
  **0.800**; hover recolors the + button (readPixels idle
  `[13,89,51,255]` → hover `[33,212,115,255]`); slider fill pixel green.
- WebGPU: adapter `google/swiftshader`, status `rendering`, readback
  center pixel `[41,242,128,255]` (orb green), corner `[5,18,13,255]`.

## Honest platform limits

- **No physical GPU in this VM.** Chrome renders through SwiftShader
  (software Vulkan), so fps here (~10–13 at 960×560) says nothing about
  real-GPU performance. The API path, shaders and interaction are real.
- In this Chrome/SwiftShader build, initializing **WebGPU in the same
  page as WebGL2 kills the WebGL context**, and the WebGPU canvas does
  not composite in headless (white) even though offscreen rendering +
  readback work. That is why the driver tests `index.html?nogpu` and
  `webgpu.html` separately, and why webgpu.html also paints the CPU
  readback frame (labelled) as visual proof. On a real GPU both APIs
  coexist in `index.html` as written.
- This is a UI *prototype*, not yet wired into the Scargox compiler or
  its app DSL; shapes/text are batched per frame in JS.
