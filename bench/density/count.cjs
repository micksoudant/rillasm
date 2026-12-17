const fs=require("node:fs"),{getEncoding}=require("js-tiktoken"),crypto=require("node:crypto");
const corpus=JSON.parse(fs.readFileSync(process.argv[2]||0));
const results={programs:{},totals:{}};
const encs=["o200k_base","cl100k_base"].map(k=>[k,getEncoding(k)]);
for(const [file,row] of Object.entries(corpus)){
    const dest=results.programs[file]={assembly:row.assembly,verified:row.verified,counts:{}};
    const totals=results.totals[file.split("/")[0]]??={};
    for(const [form,s] of Object.entries(row.variants)){
        const counts=dest.counts[form]=Object.fromEntries(encs.map(([k,t])=>[k,t.encode(s).length]));
        counts.bytes=Buffer.byteLength(s);counts.characters=Array.from(s).length;
        const sum=totals[form]??={};
        for(const [k,v] of Object.entries(counts))sum[k]=(sum[k]||0)+v;
        counts.sha256=crypto.createHash("sha256").update(s).digest("hex");
    }
}
console.log(JSON.stringify(results,null,2))
