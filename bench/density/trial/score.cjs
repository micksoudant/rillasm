const fs=require("node:fs"),path=require("node:path"),{getEncoding}=require("js-tiktoken");
const data=JSON.parse(fs.readFileSync(path.join(__dirname,"submissions.json")));
const results={};
for(const encoding of ["o200k_base","cl100k_base"]){
    const t=getEncoding(encoding), n=s=>t.encode(s).length;
    const groups=results[encoding]={};
    for(const trial of data){
        const g=groups[trial.mode]??={contexts:0,tasks:0,attempts:0,firstBuilt:0,firstPass:0,finalPass:0,
            cards:0,briefs:0,editInputs:0,allDrafts:0,finalSource:0,feedback:0};
        g.contexts++;g.cards+=n(trial.card);g.briefs+=n(trial.brief);g.editInputs+=n(trial.edit);
        for(const rows of Object.values(trial.tasks)){
            const pass=r=>r.built&&r.passed===r.total;
            g.tasks++;g.attempts+=rows.length;g.firstBuilt+=+rows[0].built;
            g.firstPass+=+pass(rows[0]);g.finalPass+=+pass(rows.at(-1));
            g.finalSource+=n(rows.at(-1).source);
            for(const r of rows){g.allDrafts+=n(r.source);g.feedback+=n(r.feedback+"\n")}
        }
    }
    for(const g of Object.values(groups)){
        g.proxy=g.cards+g.briefs+g.editInputs+g.allDrafts+g.feedback;
        g.proxyPerCorrect=g.finalPass?g.proxy/g.finalPass:null;
        g.withCardReloadPerCorrect=g.finalPass?(g.proxy+g.cards*2)/g.finalPass:null;
    }
}
console.log(JSON.stringify(results,null,2))
