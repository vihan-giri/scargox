// Runs .wasm modules produced by scargox_wasm.py from real .scargox source.
// Usage: node run_wasm.mjs <module.wasm> [--call name arg...]
// Provides the env.print_* host imports and prints captured program output.
import fs from "fs";

export async function loadModule(path) {
  const bytes = fs.readFileSync(path);
  let out = "";
  let memory = null;
  const imports = {
    env: {
      print_i64: (v) => { out += v.toString(); },
      print_str: (ptr, len) => {
        out += new TextDecoder().decode(
          new Uint8Array(memory.buffer, ptr, len));
      },
      print_newline: () => { out += "\n"; },
    },
  };
  const { instance } = await WebAssembly.instantiate(bytes, imports);
  memory = instance.exports.memory;
  return { instance, output: () => out };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const path = process.argv[2];
  if (!path) { console.error("usage: node run_wasm.mjs <module.wasm>"); process.exit(2); }
  const { instance, output } = await loadModule(path);
  if (typeof instance.exports.main === "function") instance.exports.main();
  process.stdout.write(output());
}
