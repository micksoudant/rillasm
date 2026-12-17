// Exercise the WebAssembly actually embedded in the offline edition.
const fs = require('node:fs')
const {execFileSync} = require('node:child_process')
const assert = require('node:assert/strict')
const [, , html, native] = process.argv
const payload = fs.readFileSync(html,'utf8').match(/boot\("([A-Za-z0-9+/=]+)"\)/)[1]
const mod = new WebAssembly.Module(Buffer.from(payload,'base64'))
const env = Object.create(null)
for (const {module,kind,name} of WebAssembly.Module.imports(mod)) {
  assert.equal(module,'env')
  assert.equal(kind,'function')
  env[name] = () => { throw Error('simulation called host '+name) }
}
const game = new WebAssembly.Instance(mod,{env}).exports
const fixtures = ['11111321111111211211132141','111113211111111112211132141',
                  '1111111111111121121111','111113212111112112111321431211']
let state = 0x7abcdef1
function rand() {
  state = (Math.imul(state,1664525) + 1013904223) >>> 0
  return state
}
const trials = fixtures.map((s,i)=>[i===1?1:17,s])
for (let i=0;i<1000;i++) {
  const keys = Array.from({length:128},()=> '1111122234405'[rand()%13]).join('')
  trials.push([rand(),keys])
}
const lines = []
for(let i=0;i<trials.length;i+=32) {
  const args = trials.slice(i,i+32).flat().map(String)
  lines.push(...execFileSync(native,args,{encoding:'utf8',timeout:5000}).trim().split('\n'))
}
let idx = 0, rejected = 0
for (const [seed,keys] of trials) {
  game.launch(seed,1)
  for (const k of keys) {
    const ok = game.step(+k)
    rejected += !ok
    assert.equal(ok+' '+(game.summary()>>>0), lines[idx++], 'seed '+seed+' step '+idx)
  }
}
assert.equal(idx,lines.length)
console.log({trials:trials.length,steps:idx,rejected})
