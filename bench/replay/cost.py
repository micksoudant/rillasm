"""Visible text per correct repair. Count whole fields using the two historical tokenizers."""
import json
from pathlib import Path
import subprocess as sp
from trial import HERE,COMMANDS,TARGETS

answers=json.loads((HERE/"answers.json").read_bytes())
scores=json.loads((HERE/"scores.json").read_bytes())
fields={}
for key,events in answers.items():
    parts=dict(instruction=[(HERE/"instructions.txt").read_text()],commands=[],edits=[],responses=[])
    for event in events:
        args=event["args"]
        parts["commands"].append(("./rill " if args in COMMANDS.values() else "./")+" ".join(args))
        parts["responses"].append(event["output"])
        if event["source"]:
            parts["edits"].append(event["source"])
    fields[key]=parts
texts=list(dict.fromkeys(t for p in fields.values() for g in p.values() for t in g))
js="""const {getEncoding}=require('js-tiktoken'), lines=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
console.log(JSON.stringify(Object.fromEntries(['o200k_base','cl100k_base'].map(k=>{
    const t=getEncoding(k);return [k,lines.map(s=>t.encode(s).length)]}))))"""
def passes(entry):
    return entry["failures"]==dict.fromkeys(TARGETS,[])
report={}
for enc,counts in json.loads(sp.check_output(["node","-e",js],input=json.dumps(texts).encode())).items():
    length=dict(zip(texts,counts,strict=True))
    authors={}
    for k,p in fields.items():
        scoreset=scores[k]["scores"]
        parts={f:sum(length[s] for s in group) for f,group in p.items()}
        authors[k]=dict(parts=parts,total=sum(parts.values()),first=passes(scoreset[0]),
                        final=passes(scoreset[-1]),elapsed_ms=answers[k][-1]["elapsed_ms"])
    total=sum(row["total"] for row in authors.values())
    correct=sum(row["final"] for row in authors.values())
    report[enc]=dict(authors=authors,total=total,correct=correct,per_correct=total/correct if correct else None)
print(json.dumps(report,indent=2))
