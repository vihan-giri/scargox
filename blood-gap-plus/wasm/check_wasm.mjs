// Assertions for the three modules compiled from real .scargox source.
// Run via test_wasm.py (which compiles first), or: node check_wasm.mjs
import fs from "fs";
import { loadModule } from "./run_wasm.mjs";

const here = new URL("./build/", import.meta.url);
let checks = 0;
function eq(actual, expected, label) {
  checks++;
  if (actual !== expected) {
    console.error(`FAIL ${label}: got ${JSON.stringify(actual)}, want ${JSON.stringify(expected)}`);
    process.exit(1);
  }
}

for (const name of ["fibonacci", "game_score", "collatz"]) {
  const bytes = fs.readFileSync(new URL(`${name}.wasm`, here));
  eq(bytes.subarray(0, 4).toString("latin1"), "\0asm", `${name} magic`);
  eq(WebAssembly.validate(bytes), true, `${name} WebAssembly.validate`);
}

// examples/fibonacci.scargox — recursion + for range + println
{
  const { instance, output } = await loadModule(new URL("fibonacci.wasm", here).pathname);
  instance.exports.main();
  eq(output(), "0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n55\n89\n144\n233\n377\n", "fibonacci main output");
  eq(instance.exports.fib(20n), 6765n, "fib(20) direct export call");
  eq(instance.exports.fib(0n), 0n, "fib(0)");
}

// examples/game_score.scargox — else-if chains, +=, multi-arg println with strings
{
  const { instance, output } = await loadModule(new URL("game_score.wasm", here).pathname);
  instance.exports.main();
  eq(output().trimEnd().split("\n").at(-1), "You win!", "game_score last line");
  eq(instance.exports.level_for(825n), 4n, "level_for(825)");
  eq(instance.exports.level_for(99n), 1n, "level_for(99)");
  eq(instance.exports.level_for(1000n), 5n, "level_for(1000)");
}

// programs/collatz.scargox — while, %, elif, and/or, break/continue, repeat
{
  const { instance, output } = await loadModule(new URL("collatz.wasm", here).pathname);
  instance.exports.main();
  eq(output(),
    "collatz 27 steps: 111\n" +
    "collatz 97 steps: 118\n" +
    "primes up to 100 (excluding 13): 24\n" +
    "repeat total: 50\n" +
    "4th number not divisible by 3 or 5: 7\n" +
    "grade_band 82: 2 grade_band 40: 4\n" +
    "abs/min/max: 42 3 7\n",
    "collatz main output");
  eq(instance.exports.collatz_steps(27n), 111n, "collatz_steps(27) direct");
  eq(instance.exports.is_prime(97n), 1n, "is_prime(97)");
  eq(instance.exports.is_prime(91n), 0n, "is_prime(91)");
}

console.log(`wasm check OK: ${checks} assertions passed in Node ${process.version}`);
