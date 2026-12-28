import fs from "fs";
const bytes=fs.readFileSync(new URL("./demo.wasm",import.meta.url));
const {instance}=await WebAssembly.instantiate(bytes);
const f=instance.exports.f;
console.log("f(6,7)=",f(6,7),"f(0,99)=",f(0,99));
if(f(6,7)!==43||f(0,99)!==1) process.exit(1);
console.log("wasm OK: hand-emitted module runs in Node");
