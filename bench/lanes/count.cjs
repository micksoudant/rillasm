const rows=require("./answers.json"),tok=require("js-tiktoken");
const counts={};
for(const name of ["o200k_base","cl100k_base"]){
    const t=tok.getEncoding(name);
    counts[name]=rows.map(({mode,packet,source,assembly,failure})=>{
        if(failure||JSON.stringify(assembly)!==JSON.stringify(rows[0].assembly)) throw Error(mode+" mismatch");
        const card=t.encode(packet).length, draft=t.encode(source).length;
        return {mode,card,draft,total:card+draft};
    });
}
console.log(JSON.stringify(counts,null,2))
