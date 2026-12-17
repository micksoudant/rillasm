// Feed the same timed fragments into the actual offline page's wasm payload.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const [, , html, data] = process.argv
const payload = fs.readFileSync(html,'utf8').match(/boot\("([A-Za-z0-9+/=]+)"\)/)[1]
const mod = new WebAssembly.Module(Buffer.from(payload,'base64'))
const env = Object.create(null)
for (const {module,kind,name} of WebAssembly.Module.imports(mod)) {
  assert.equal(module,'env')
  assert.equal(kind,'function')
  env[name] = Math[name] ?? (() => { throw Error('simulation called host '+name) })
}
const game = new WebAssembly.Instance(mod,{env}).exports
const counts = {}
let seed = -1, steps = 0, frames = 0
for (const line of fs.readFileSync(data,'utf8').trim().split('\n')) {
  const [text,hash,mask] = line.split(' ')
  if (text.startsWith('1111')) {
    game.launch(++seed,1)
  }
  const bytes = Buffer.from(text+'\0')
  assert.ok(bytes.length<131072)
  new Uint8Array(game.memory.buffer,game.payload(),bytes.length).set(bytes)
  const detail = 'seed '+seed+' step '+steps+' fragment '+text
  assert.ok(game.runLog(),detail)
  assert.equal(game.summary()>>>0,+hash,detail)
  let m = 0
  for (let k=1;k<=4;k++) if (game.ready(k)) m |= 1<<k
  assert.equal(m,+mask,detail)
  for(const [,n] of text.matchAll(/\.(\d+);/g))frames+=Number(n)
  steps++
  counts[game.status()]=(counts[game.status()]??0)+1
}
assert.equal(seed,1535)
console.log({duels:seed+1,steps,frames,counts})
