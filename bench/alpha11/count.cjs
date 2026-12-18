// Count each task component separately. Include every submitted draft and reply.
const fs=require("fs"), path=require("path"), {getEncoding}=require("js-tiktoken")
const read=f=>fs.readFileSync(path.join(__dirname,f),"utf8")
const {guides,samples}=JSON.parse(read("trials.json"))
for(const enc of ["o200k_base","cl100k_base"]){
  const codec=getEncoding(enc), tokens=s=>codec.encode(s).length
  console.log(enc,"id guide brief task final allDrafts replies commands measured")
  for(const [id,drafts] of Object.entries(samples)){
    const guide=tokens(guides[id[0]]), brief=tokens(read("brief.txt"))
    const task=tokens(read(id.slice(1,-1)+".txt"))
    const sum=k=>drafts.reduce((n,d)=>n+tokens(d[k]),0)
    const source=sum("source"), replies=sum("reply")
    const commands=tokens("cat SKILL.md task.txt")+drafts.reduce((n,d)=>
      n+tokens("./submit <<'EOF'\n"+d.source+"EOF"),0)
    console.log(id,guide,brief,task,tokens(drafts.at(-1).source),source,replies,commands,guide+brief+task+commands+replies)
  }
}
