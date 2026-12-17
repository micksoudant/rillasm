"""Charge visible material on every attempt. Edits cost their actual payload."""
from pathlib import Path
import json
import subprocess as sp
import sys
from oracle import sha

HERE=Path(__file__).resolve().parent
ENCODE="""
const t=require('js-tiktoken'), fields=JSON.parse(require('fs').readFileSync(0,'utf8')), r={}
for(const name of ["o200k_base","cl100k_base"]){
    const enc=t.getEncoding(name)
    r[name]=fields.map(s=>enc.encode(s,[],[]).length)
}
console.log(JSON.stringify(r))
"""

def metrics(rows,results):
    fields=[(HERE.parents[1]/"apps/skylark.rill").read_text()]
    refs={}
    totals={}
    for name,events in rows.items():
        categories={"instructions":[len(fields)],"commands":[],"material":[],"feedback":[],"submitted":[]}
        fields.append((HERE/"instructions.txt").read_text())
        tries=results[name]
        count=0
        for e in events:
            cmd=e["cmd"]
            categories["commands"].append(len(fields))
            fields.append("./"+cmd)
            editing=cmd in ("submit","edit")
            categories["feedback" if editing else "material"].append(len(fields))
            fields.append(e["answer"])
            if editing:
                if sha(e["source"].encode())!=tries[count]["source"]: raise ValueError(name)
                count+=1
                categories["submitted"].append(len(fields))
                fields.append(e["payload"])
        if count!=len(tries): raise ValueError("drafts")
        refs[name]=categories,len(fields)
        fields.append(events[-1].get("source",""))
        totals[name]=dict(attempts=count,first=bool(tries and tries[0]["passed"]),final=bool(tries and tries[-1]["passed"]),
                          elapsed_ms=events[-1].get("elapsed_ms"))
    successes=sum(t["final"] for t in totals.values())
    report=dict(authors=totals,correct=successes,proxy={})
    encoded=json.loads(sp.check_output(["node","-e",ENCODE],input=json.dumps(fields).encode()))
    for encoding,counts in encoded.items():
        result={}
        for name,(categories,final) in refs.items():
            detail={k:sum(counts[i] for i in v) for k,v in categories.items()}
            result[name]=dict(total=sum(detail.values()),parts=detail,final_source=counts[final])
        full=sum(r["total"] for r in result.values())
        report["proxy"][encoding]=dict(authors=result,original_source=counts[0],
            total=full,per_correct=full/successes if successes else None)
    return report

if __name__=="__main__":
    print(json.dumps(metrics(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),indent=2))
