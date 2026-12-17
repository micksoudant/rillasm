// Optional dependency for this experiment only: js-tiktoken.
const {getEncoding} = require("js-tiktoken");
const fs = require("node:fs");
const path = require("node:path");
const cp = require("node:child_process");
const root = path.join(__dirname, "..");
const compact = fs.readFileSync(path.join(root,"examples/kernels.rill"), "utf8").trim().split(/\n+/);
const header = (args, ret, body) => `@kernel\ndef ${args} -> ${ret}:\n    ${body}`;
const full = [
    header("dot(a: In[u32], b: In[u32])", "u32", "return sum(a * b)"),
    header("mix(out: Out[u32], a: In[u32], b: In[u32], gain: u32)", "void", "store(out, a * gain + b)"),
    header("distance(a: In[u32], b: In[u32])", "u32", "return sum((a - b) * (a - b))"),
    header("checksum(a: In[u32])", "u32", "return sum((a ^ 2654435769) * 16777619)")
];
const python = [
    "def dot(a, b): return sum(x * y for x, y in zip(a, b)) & 0xffffffff",
    "def mix(out, a, b, gain):\n    for i in range(len(a)): out[i] = (a[i] * gain + b[i]) & 0xffffffff",
    "def distance(a, b): return sum((x - y) ** 2 for x, y in zip(a, b)) & 0xffffffff",
    "def checksum(a): return sum((x ^ 2654435769) * 16777619 for x in a) & 0xffffffff"
];
const c = fs.readFileSync(path.join(__dirname, "baseline.c"), "utf8").trim().split(/\n\n/).slice(1);
function asm(input) {
    const dir = fs.mkdtempSync(path.join(require("node:os").tmpdir(),"rill-"));
    const file = path.join(dir,"source.rill");
    fs.writeFileSync(file, input);
    try { return cp.execFileSync(path.join(root, "rill"), ["asm", file, "--target","avx2","--backend","direct"], {stdio:["ignore","pipe","pipe"],timeout:5000,encoding:"utf8"}).trim(); }
    finally { fs.unlinkSync(file); fs.rmdirSync(dir); }
}
const rows = compact.map((s,i) => {
    const assembly = asm(s);
    if (assembly !== asm(full[i])) throw Error("different code");
    return {compact:s, explicit:full[i], python:python[i], c:c[i], assembly};
});
for (const enc of ["o200k_base","cl100k_base"]) {
    const tokenizer = getEncoding(enc);
    const counts = rows.map(r => Object.fromEntries(Object.entries(r).map(([k,v])=>[k,tokenizer.encode(v).length])));
    const total = Object.fromEntries(Object.keys(rows[0]).map(k=>[k,counts.reduce((s,r)=>s+r[k],0)]));
    const skillTokens = tokenizer.encode(fs.readFileSync(path.join(root,"skills/rillasm/SKILL.md"),"utf8")).length;
    console.log(JSON.stringify({enc,counts,total,skillTokens}));
}
