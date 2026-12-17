// Test the compiler's standalone wasm library against recorded native calls.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const trace = require("./trace.json");
const wasm = new WebAssembly.Module(fs.readFileSync(process.argv[2]));
assert.deepEqual(WebAssembly.Module.imports(wasm), []);
const api = new WebAssembly.Instance(wasm).exports;
api.memory.grow(1);
const base = api.__heap_base.value;
const words = new Uint32Array(api.memory.buffer, base, 12);
for (const {fn, a, b, mask, out} of trace) {
  words.fill(0xdeadbeef);
  words.set(a);
  words.set(b,4);
  const args = [base,base+16];
  if (fn==="sail") args.push(mask);
  api["rill_"+fn](...args,base+32,BigInt(a.length));
  assert.deepEqual([...words.slice(8,8+a.length)],out);
  assert.equal(words[8+a.length],0xdeadbeef);
}
console.log("Passed", trace.length, "WebAssembly calls.");
