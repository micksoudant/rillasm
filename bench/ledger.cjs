// Node + js-tiktoken 1.0.21. Pass a git archive of 369c7dd as the first argument.
const {getEncoding} = require("js-tiktoken");
const fs=require("node:fs"), path=require("node:path"), cp=require("node:child_process");
const crypto=require("node:crypto"), os=require("node:os");
const root=path.resolve(__dirname,".."), old=path.resolve(process.argv[2]);
const codecs=Object.fromEntries(["o200k_base","cl100k_base"].map(k=>[k,getEncoding(k)]));
const tokens=src=>Object.fromEntries(Object.entries(codecs).map(([k,v])=>[k,v.encode(src).length]));
const read=file=>fs.readFileSync(file,"utf8");
const sha=s=>crypto.createHash("sha256").update(s).digest("hex");
const dir=fs.mkdtempSync(path.join(os.tmpdir(),"rill-cost-"));
const out={apps:{},skill_docs:{},blind:{},added_lines:{},matched:{}};
for (const ext of ["rs","go"]) out.matched[ext]=tokens(read(path.join(root,"bench/fastgrep."+ext)));
function measure(base,file) {
    const source=read(file);
    const run=(...args)=>cp.execFileSync(path.join(base,"rill"),args,{stdio:["ignore","pipe","pipe"],encoding:"utf8",timeout:60000});
    const result={sha256:sha(source),authored:tokens(source)};
    const target=file.endsWith("base64.rill")?"dispatch":"x86-64";
    const asm=p=>run("asm",p,"--target",target);
    const original=asm(file);
    result.asm_sha256=sha(original);
    for(const mode of ["expand","compact"]){
        const p=path.join(dir,mode);
        run(mode,file,"-o",p);
        result[mode]=tokens(read(p));
        if(asm(p)!==original) throw Error(mode+" assembly mismatch for "+file);
    }
    return result;
}
for (const [label,base] of [["old",old],["current",root]]){
    out.skill_docs[label]=Object.fromEntries(["SKILL.md","references/apps.md","references/language.md"].map(k=>[k,tokens(read(path.join(base,"skills/rillasm",k)))]));
}
const files=fs.readdirSync(path.join(root,"apps")).filter(k=>k.endsWith(".rill")).map(k=>"apps/"+k);
for(const file of [...files,"examples/lines.rill","examples/kernels.rill","examples/scan.rill"]){
    const tag=path.basename(file,".rill");
    const entry=out.apps[tag]={current:measure(root,path.join(root,file))};
    if(fs.existsSync(path.join(old,file))) entry.old=measure(old,path.join(old,file));
    for (const [k,ext] of [["rust","rs"],["go","go"]]){
        const peer=path.join(root,"bench",tag+"."+ext);
        if(fs.existsSync(peer)) entry[k]=tokens(read(peer));
    }
}
for(const tag of ["a","b","c"]){
    const folder=path.join(root,"bench/blind",tag);
    if (!fs.existsSync(folder)) continue;
    const revisions=fs.readdirSync(folder).filter(k=>k.endsWith(".rill")).sort();
    const entries=out.blind[tag]={};
    let last=null;
    const deltas=out.added_lines[tag]={};
    for (const f of revisions) {
        const file=path.join(folder,f);
        entries[f]=tokens(read(file));
        const added=last?cp.execFileSync("python3",["-c",`import difflib,sys
a,b=[open(p).readlines() for p in sys.argv[1:]]
for op,_,_,i,j in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
    if op in ("replace","insert"): sys.stdout.writelines(b[i:j])`,last,file],{stdio:["ignore","pipe","pipe"],encoding:"utf8"}):read(file);
        deltas[f]=tokens(added);
        last=file;
    }
}
fs.rmSync(dir,{recursive:true});
console.log(JSON.stringify(out,null,2));
