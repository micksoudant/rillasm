// Run from the repository with frozen, unedited packets from prepare.py.
const fs=require("fs"),path=require("path"),crypto=require("crypto"),tok=require("js-tiktoken");
const read=file=>fs.readFileSync(file,"utf8");
const lean=process.argv.includes("--lean"),prefix=lean?"lean-":"";
const root=process.argv[2],rows=require("./"+prefix+"attempts.json");
const freeze=read(path.join(__dirname,prefix+"freeze.jsonl")).trim().split("\n").map(line=>JSON.parse(line));
const result=[];
for(const codec of ["o200k_base","cl100k_base"]){
    const e=tok.getEncoding(codec),cost=s=>e.encode(s).length;
    for(const {packet:i,attempts,checks,cases,final} of rows){
        const doc=f=>read(path.join(root,String(i),f));
        for(const [f,digest] of Object.entries(freeze[i])){
            if(crypto.createHash("sha256").update(doc(f)).digest("hex")!==digest) throw Error(f+" mismatch");
        }
        const files=["brief.txt","skill/SKILL.md","main.rill"];
        if(!lean && i!==3) files.push("skill/references/apps.md");
        if(!lean && (i===0||i===3)) files.push("digits.rill","rill.json","skill/references/contract.md");
        const context=files.reduce((n,f)=>n+cost(doc(f)),0);
        const tools=attempts.reduce((n,a)=>n+cost("./rill "+a.args.join(" "))+cost(a.err)+cost(a.out),0);
        const drafts=[...new Set([...attempts.map(a=>a.source),final])].filter(s=>s!==doc("main.rill"));
        const edits=drafts.reduce((n,s)=>n+cost(s),0);
        const ms=attempts.reduce((n,a)=>n+a.ms,0);
        result.push({codec,i,context,tools,edits,total:context+tools+edits,ms,calls:attempts.length,passed:checks.at(-1),cases});
    }
}
console.log(JSON.stringify(result,null,2));
