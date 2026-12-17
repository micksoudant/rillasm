// Exercise the published JSON contracts using a separate draft 2020-12 validator.
const assert = require("node:assert/strict")
const fs = require("node:fs")
const path = require("node:path")
const os = require("node:os")
const {spawnSync} = require("node:child_process")
const Ajv = require("ajv/dist/2020")
const root = path.resolve(__dirname, "..")
const temp = fs.mkdtempSync(path.join(os.tmpdir(), "rill-schema-"))
const ajv = new Ajv({strict: true, allErrors: true})
const compile = name => ajv.compile(require("../docs/schema/1/" + name + ".json"))
const response = compile("response"), manifest = compile("project"), tune = compile("tune")
const check = (validate, data, expected=true) => {
  assert.equal(validate(data), expected, JSON.stringify(validate.errors || data))
}
function run(args, input="", status=0, validate=response) {
  const file=path.join(temp,"input")
  fs.writeFileSync(file,input)
  const fd=fs.openSync(file,"r")
  let cmd
  try {
    cmd = spawnSync(path.join(root,"rill"), args, {cwd:temp, stdio:[fd,"pipe","pipe"], encoding:"utf8", timeout:30000})
  } finally {
    fs.closeSync(fd)
  }
  assert.equal(cmd.status,status,cmd.stderr || String(cmd.error))
  assert.equal(status ? cmd.stdout : cmd.stderr,"")
  const data = JSON.parse(status ? cmd.stderr : cmd.stdout)
  check(validate,data)
  if (validate === response) assert.equal(data.ok, status === 0)
  return data
}

try {
  const app = path.join(root,"examples/projects/rollup")
  const config = JSON.parse(fs.readFileSync(path.join(app,"rill.json"),"utf8"))
  check(manifest,config)
  for (const bad of [{version:true},{entry:"../bad.rill"},{unknown:0},{tests:[{}]},
                     {tests:[{stdout:"",exit:256}]},{tests:[{stdout:"",args:["\0"]}]}]) {
    const data={...config,...bad}
    check(manifest,data,false)
    fs.writeFileSync(path.join(temp,"rill.json"),JSON.stringify(data))
    fs.writeFileSync(path.join(temp,"main.rill"),"def main():return 0")
    assert.equal(run(["check",".","--json"],"",1).error.code,"E_PROJECT")
  }
  const src="@record\nclass Cell:\n n:u64\ndef add(a:Span[Cell]):a[0].n+=1\ndef main():return 0"
  const symbols=run(["symbols","-"],src)
  assert.equal(symbols.symbols.add.layouts.a,"Cell")
  assert.deepEqual(symbols.symbols.add.order,["a"])
  assert.deepEqual(symbols.symbols.main.order,[])
  const sorted=run(["symbols","-"],"def f(z,a,b):return")
  assert.deepEqual(sorted.symbols.f.order,["z","a","b"])
  sorted.symbols.f.order.push("a")
  check(response,sorted,false)
  delete symbols.symbols.Cell.stride
  check(response,symbols,false)
  const valid=run(["check",app,"--json"])
  valid.functions["lines.add"].abi="unexpected"
  check(response,valid,false)
  for (const expected of ["miss","hit"]) {
    const build=run(["build",app,"--json","--cache","cache","-o","game"])
    assert.equal(build.cache,expected)
    build.routes.main="unknown"
    check(response,build,false)
  }
  const tests=run(["test",app,"--json"])
  assert.equal(tests.passed,config.tests.length)
  check(response,{...tests,passed:0},false)
  for (const [args,status] of [[[],1],[["--name","x"],2],[["--target","bad"],2]]) {
    const failure=run(["check","-","--json",...args],"def main():return missing",status)
    assert.equal(failure.error.file,status===2?"<cli>":"-")
    failure.error.column=0
    check(response,failure,false)
  }
  if (process.argv.includes("--tune")) {
    for (const flags of [[],["--brief"]]) {
      const row=run(["tune","-","--sizes","1024",...flags],"def total(a):return sum(a)",0,tune)
      assert.equal("samples_ns" in row.results[0],flags.length===0)
      delete row.results[0].ns.u1
      check(tune,row,false)
    }
  }
  console.log("Verified project, check, symbols, test, build and error schemas" +
              (process.argv.includes("--tune") ? " plus both tuner reports." : "."))
} finally {
  fs.rmSync(temp,{recursive:true,force:true})
}
