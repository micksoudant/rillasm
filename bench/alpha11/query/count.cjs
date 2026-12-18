const fs=require("fs"),path=require("path"),{getEncoding}=require("js-tiktoken")
const read=f=>fs.readFileSync(path.join(__dirname,f),"utf8")
const trials=JSON.parse(read("trials.json"))
for(const enc of ["o200k_base","cl100k_base"]){
  const codec=getEncoding(enc), tokens=s=>codec.encode(s).length
  console.log(enc,"id guide brief task context source commands reply measured")
  for(const [key,row] of Object.entries(trials)){
    const guide=tokens(JSON.parse(read("../trials.json")).guides.d),brief=tokens(read("brief.txt"))
    const task=tokens(read(row.task+".txt")),context=tokens(row.context),reply=tokens(row.reply)
    const cmds=tokens("cat SKILL.md task.txt")+tokens("./context")+tokens("./submit <<'EOF'\n"+row.source+"EOF")
    console.log(key,guide,brief,task,context,tokens(row.source),cmds,reply,guide+brief+task+context+cmds+reply)
  }
}
