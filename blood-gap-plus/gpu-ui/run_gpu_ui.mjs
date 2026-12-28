// Drives the GPU UI in headless Chrome over CDP with REAL mouse input
// (Input.dispatchMouseEvent), verifies state + GPU-readback pixels, and
// saves a screenshot + results JSON under proof/.
// Usage: node run_gpu_ui.mjs   (CHROME_BIN env overrides the Chrome path)
import { spawn } from "child_process";
import fs from "fs";
import os from "os";
import path from "path";
import { fileURLToPath } from "url";

const here = path.dirname(fileURLToPath(import.meta.url));
const proofDir = path.join(here, "proof");
fs.mkdirSync(proofDir, { recursive: true });

function findChrome() {
  const candidates = [
    process.env.CHROME_BIN,
    path.join(os.homedir(), "workspace/tools/google-chrome-159/opt/google/chrome/chrome"),
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
  ].filter(Boolean);
  for (const c of candidates) if (fs.existsSync(c)) return c;
  throw new Error("Chrome not found; set CHROME_BIN");
}

const chrome = spawn(findChrome(), [
  "--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
  "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
  "--enable-unsafe-webgpu",
  "--remote-debugging-port=0", "--window-size=1100,900",
  "--user-data-dir=" + fs.mkdtempSync(path.join(os.tmpdir(), "gpu-ui-chrome-")),
  "about:blank",
], { stdio: ["ignore", "ignore", "pipe"] });

const wsUrl = await new Promise((resolve, reject) => {
  let buf = "";
  const timer = setTimeout(() => reject(new Error("Chrome DevTools timeout")), 30000);
  chrome.stderr.on("data", (d) => {
    buf += d;
    const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
    if (m) { clearTimeout(timer); resolve(m[1]); }
  });
  chrome.on("exit", (c) => reject(new Error(`Chrome exited early (${c})`)));
});

// Minimal CDP client over the browser websocket (flattened sessions).
const ws = new WebSocket(wsUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let nextId = 1;
const pending = new Map();
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(JSON.stringify(msg.error)));
    else resolve(msg.result);
  }
};
function send(method, params = {}, sessionId) {
  const id = nextId++;
  ws.send(JSON.stringify({ id, method, params, sessionId }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let failures = 0;
function check(label, cond, detail = "") {
  console.log(`${cond ? "PASS" : "FAIL"} ${label}${detail ? " — " + detail : ""}`);
  if (!cond) failures++;
}

try {
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await send("Target.attachToTarget",
    { targetId, flatten: true });
  const S = (m, p) => send(m, p, sessionId);
  await S("Page.enable");
  await S("Runtime.enable");
  await S("Emulation.setDeviceMetricsOverride",
    { width: 1100, height: 900, deviceScaleFactor: 1, mobile: false });
  await S("Page.navigate", { url: "file://" + path.join(here, "index.html?nogpu") });

  const ev = async (expr) => {
    const r = await S("Runtime.evaluate",
      { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails)
      throw new Error("page error: " + JSON.stringify(r.exceptionDetails.text));
    return r.result.value;
  };
  for (let i = 0; i < 100 && !(await ev("window.__gpuUi && __gpuUi.ready")); i++)
    await sleep(200);
  check("page ready (WebGL2 + WebGPU probe finished)",
        await ev("__gpuUi.ready") === true);
  await sleep(1200); // let frames accumulate for an fps reading

  const rect = await ev(`(()=>{const r=document.getElementById('gl')
    .getBoundingClientRect(); return {x:r.x,y:r.y};})()`);
  const layout = await ev("__gpuUi.layout");
  const stats0 = await ev("__gpuUi.stats()");
  console.log("renderer:", stats0.renderer);
  console.log("webgpu:", JSON.stringify(stats0.webgpu));
  check("WebGL2 context live", /WebGL 2/.test(stats0.webglVersion), stats0.webglVersion);
  check("WebGL context not lost", stats0.contextLost === false);

  const center = (r) => ({ x: rect.x + r.x + r.w / 2, y: rect.y + r.y + r.h / 2 });
  const mouse = (type, x, y, buttons = 0) =>
    S("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons,
                                    clickCount: type === "mousePressed" ? 1 : 0 });
  async function click(r) {
    const c = center(r);
    await mouse("mouseMoved", c.x, c.y);
    await mouse("mousePressed", c.x, c.y, 1);
    await sleep(60);
    await mouse("mouseReleased", c.x, c.y, 0);
    await sleep(120);
  }

  // Pixel proof: plus-button color changes on hover (GPU readback).
  const plus = layout.plus;
  const pxIdle = await ev(`__gpuUi.sampleAt(${plus.x + 6}, ${plus.y + 6})`);
  const pc = center(plus);
  await mouse("mouseMoved", pc.x, pc.y);
  await sleep(150);
  const pxHover = await ev(`__gpuUi.sampleAt(${plus.x + 6}, ${plus.y + 6})`);
  check("hover recolors button (readPixels)",
        JSON.stringify(pxIdle) !== JSON.stringify(pxHover),
        `idle=${pxIdle} hover=${pxHover}`);

  await click(plus); await click(plus); await click(plus);
  await click(layout.minus);
  let st = await ev("({...__gpuUi.state})");
  check("counter +3 -1 = 2 via real mouse clicks", st.count === 2,
        `count=${st.count}`);

  await click(layout.toggle);
  st = await ev("({...__gpuUi.state})");
  check("toggle flips ON", st.toggle === true);

  // Drag slider to ~80%.
  const s = layout.slider;
  const sx0 = rect.x + s.x + s.w * 0.35, sy = rect.y + s.y + s.h / 2;
  const sx1 = rect.x + s.x + s.w * 0.80;
  await mouse("mouseMoved", sx0, sy);
  await mouse("mousePressed", sx0, sy, 1);
  for (let i = 1; i <= 8; i++) {
    await mouse("mouseMoved", sx0 + (sx1 - sx0) * i / 8, sy, 1);
    await sleep(40);
  }
  await mouse("mouseReleased", sx1, sy, 0);
  await sleep(150);
  st = await ev("({...__gpuUi.state})");
  check("slider drag to ~80%", Math.abs(st.slider - 0.80) < 0.03,
        `slider=${st.slider.toFixed(3)}`);

  // Filled part of the track must be accent-green in the framebuffer.
  const pxFill = await ev(`__gpuUi.sampleAt(${s.x + 100}, ${s.y + 7})`);
  check("slider fill pixel is green", pxFill[1] > 150 && pxFill[1] > pxFill[0] + 60,
        `pixel=${pxFill}`);

  const stats1 = await ev("__gpuUi.stats()");
  check("frames rendering (SwiftShader software rasterizer)",
        stats1.frames > 20, `${stats1.frames} frames, fps=${stats1.fps}`);

  await mouse("mouseMoved", rect.x + 480, rect.y + 30); // park cursor
  await sleep(400);
  const shot = await S("Page.captureScreenshot", { format: "png" });
  const shotPath = path.join(proofDir, "gpu-ui.png");
  fs.writeFileSync(shotPath, Buffer.from(shot.data, "base64"));

  // Phase 2: WebGPU on its own page/target. In this Chrome/SwiftShader
  // build, WebGPU + WebGL2 in one page kills the WebGL context, so the
  // WebGPU proof runs separately (index.html still combines both for
  // real-GPU machines).
  const t2 = await send("Target.createTarget", { url: "about:blank" });
  const s2 = (await send("Target.attachToTarget",
    { targetId: t2.targetId, flatten: true })).sessionId;
  const S2 = (m, p) => send(m, p, s2);
  await S2("Page.enable"); await S2("Runtime.enable");
  await S2("Emulation.setDeviceMetricsOverride",
    { width: 760, height: 900, deviceScaleFactor: 1, mobile: false });
  await S2("Page.navigate",
    { url: "file://" + path.join(here, "webgpu.html") });
  const ev2 = async (expr) => {
    const r = await S2("Runtime.evaluate",
      { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails)
      throw new Error("webgpu page error: " + r.exceptionDetails.text);
    return r.result.value;
  };
  for (let i = 0; i < 100 && !(await ev2("window.__webgpuProof && __webgpuProof.ready")); i++)
    await sleep(200);
  await sleep(800);
  const gpu = await ev2("({...__webgpuProof})");
  console.log("webgpu:", JSON.stringify(gpu));
  const cp = gpu.readback?.centerPixel ?? [0, 0, 0, 0];
  check("WebGPU rendering + center-pixel readback is orb-green",
        gpu.status === "rendering" && cp[1] > 180 && cp[3] === 255,
        `center=${cp} corner=${gpu.readback?.cornerPixel}`);
  check("WebGPU frames rendering", gpu.frames > 5, `${gpu.frames} frames`);
  const shot2 = await S2("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(proofDir, "webgpu.png"),
                   Buffer.from(shot2.data, "base64"));
  console.log("screenshot:", path.join(proofDir, "webgpu.png"));

  const results = {
    when: new Date().toISOString(),
    platform: "headless Chrome, ANGLE/SwiftShader (software Vulkan; no physical GPU in this VM)",
    renderer: stats1.renderer, webglVersion: stats1.webglVersion,
    frames: stats1.frames, fps: stats1.fps,
    stateAfterInteraction: st,
    pixels: { plusIdle: pxIdle, plusHover: pxHover, sliderFill: pxFill },
    webgpu: gpu,
    screenshot: "proof/gpu-ui.png", webgpuScreenshot: "proof/webgpu.png",
    failures,
  };
  fs.writeFileSync(path.join(proofDir, "results.json"),
                   JSON.stringify(results, null, 2));
  console.log("screenshot:", shotPath, fs.statSync(shotPath).size, "bytes");
  console.log("results:", path.join(proofDir, "results.json"));
} finally {
  ws.close();
  chrome.kill("SIGKILL");
}
if (failures) { console.error(`${failures} GPU UI check(s) FAILED`); process.exit(1); }
console.log("ALL GPU UI CHECKS PASSED");
