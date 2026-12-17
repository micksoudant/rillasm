const rows=require("./short-answers.json"),tok=require("js-tiktoken"),fs=require("fs"),path=require("path");
const result={};
for(const name of ["o200k_base","cl100k_base"]){
    const t=tok.getEncoding(name),n=s=>t.encode(s).length;
    result[name]=rows.map(({mode,main,view,host},i)=>{
        const original=f=>fs.readFileSync(path.join(process.argv[2],String(i),f),"utf8");
        const context=["brief.txt","card.txt","view.src"].reduce((a,k)=>a+n(original(k)),0);
        const source=n(main)+n(view);
        return {mode,context,source,total:source+context,pass:host.passed===34};
    });
}
console.log(JSON.stringify(result,null,2))
