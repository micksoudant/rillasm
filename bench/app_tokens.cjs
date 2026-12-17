// Run with Node.js and js-tiktoken 1.0.21. No tokenizer dependency in the compiler.
const {getEncoding} = require("js-tiktoken");
const fs = require("node:fs");
const path = require("node:path");
const cp = require("node:child_process");
const os = require("node:os");
const crypto = require("node:crypto");
const root = path.join(__dirname, "..");
const tool = path.join(root,"rill");
const run = (...args) => cp.execFileSync(tool,args,{stdio:["ignore","pipe","pipe"],encoding:"utf8",timeout:30000});
const dir = fs.mkdtempSync(path.join(os.tmpdir(),"rill-forms-"));
const encs = Object.fromEntries(["o200k_base","cl100k_base"].map(k=>[k,getEncoding(k)]));
const results = {};
for (const name of ["base64","skylark"]) {
    const src = path.join(root,"apps",name+".rill");
    const full = path.join(dir,name+".explicit");
    const short = path.join(dir,name+".compact");
    run("expand",src,"-o",full);
    run("compact",full,"-o",short);
    const target = name==="base64" ? "dispatch" : "x86-64";
    const asm = file=>run("asm",file,"--target",target);
    const code = asm(src);
    const result = {target,asmSha256:crypto.createHash("sha256").update(code).digest("hex")};
    for (const [k,p] of Object.entries({original:src,explicit:full,compact:short})) {
        if (p!==src && asm(p)!==code) throw Error(name+" assembly mismatch");
        const program=fs.readFileSync(p,"utf8");
        result[k]=Object.fromEntries(Object.entries(encs).map(([id,t])=>[id,t.encode(program).length]));
    }
    results[name]=result;
    fs.unlinkSync(full);
    fs.unlinkSync(short);
}
fs.rmdirSync(dir);
console.log(JSON.stringify(results,null,2));
