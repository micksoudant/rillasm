"""Measure only material visible through the frozen protocol."""
import json
from statistics import median
import subprocess as sp
import sys
from task import HERE,MODES,ASSIGN,CHANGE,digest

JS="""const fs=require("fs"),t=require("js-tiktoken"),parts=JSON.parse(fs.readFileSync(0,"utf8")),out={};
for(const name of ["o200k_base","cl100k_base"]){
  const enc=t.getEncoding(name);out[name]=parts.map(s=>enc.encode(s,[],[]).length)
}console.log(JSON.stringify(out))"""


def metrics(rows,scores):
    costs={}
    outcome={}
    parts={}
    instructions=(HERE/"instructions.txt").read_text()
    for key,mode in ASSIGN.items():
        row,score=rows[key],scores[key]
        events=list(zip(row["edits"],score,strict=True))
        if row["mode"]!=mode or any(e["stage"]!=r["stage"] or digest(e["source"])!=r["source"] for e,r in events):
            raise ValueError(key)
        groups=[[(e,r) for e,r in events if e["stage"]==s] for s in (1,2)]
        first=[bool(g and g[0][1]["passed"]) for g in groups]
        final=[bool(g and g[-1][1]["passed"]) for g in groups]
        passed=all(final)
        outcome[key]=dict(first=first,final=final,passed=passed,attempts=[len(g) for g in groups],
             invalid=sum(not e["valid"] for e,r in events),failed=sum(not r["passed"] for e,r in events),
             elapsed_ms=events[-1][0]["elapsed_ms"] if events else None,
             first_correct_ms=[next((e["elapsed_ms"] for e,r in g if r["passed"]),None) for g in groups])
        parts[key]=dict(instructions=[instructions],packet=[row["seed"]["packet"]],
             seed=[row["seed"]["feedback"]],commands=["./open"]+["./edit"]*len(events),
             edits=[e["payload"] for e,r in events],change=[CHANGE for e,r in events if CHANGE in e["feedback"]],
             feedback=[e["feedback"].replace(CHANGE,"") for e,r in events])
        # These complete functions are reported separately from edits sent to the tool.
        parts[key]["functions"]=[g[-1][0]["source"] if g else "" for g in groups]
    pool=dict.fromkeys(s for p in parts.values() for group in p.values() for s in group)
    encodings=json.loads(sp.check_output(["node","-e",JS],cwd=HERE,input=json.dumps(list(pool)).encode()))
    for encoding,values in encodings.items():
        counts=dict(zip(pool,values,strict=True))
        authors={}
        for key,p in parts.items():
            items={k:sum(counts[s] for s in v) for k,v in p.items() if k!="functions"}
            authors[key]=dict(total=sum(items.values()),parts=items,functions=[counts[s] for s in p["functions"]])
        by_mode={}
        for m in MODES:
            keys=[k for k in ASSIGN if ASSIGN[k]==m]
            correct=[k for k in keys if outcome[k]["passed"]]
            total=sum(authors[k]["total"] for k in keys)
            feedback=sum(authors[k]["parts"][p] for k in keys for p in ("seed","feedback"))
            def rate(n):return round(n/len(correct),4) if correct else None
            by_mode[m]=dict(total=total,first=sum(all(outcome[k]["first"]) for k in keys),
                correct=len(correct),edits=sum(len(rows[k]["edits"]) for k in keys),per_correct=rate(total),
                excluding_responses=rate(total-feedback),
                edits_per_correct=rate(sum(authors[k]["parts"]["edits"] for k in keys)),
                final_median=median([authors[k]["functions"][1] for k in correct]) if correct else None,
                elapsed_median_ms=median([outcome[k]["elapsed_ms"] for k in correct]) if correct else None)
        costs[encoding]=dict(authors=authors,by_mode=by_mode)
    return dict(outcome=outcome,proxy=costs)


if __name__=="__main__":
    print(json.dumps(metrics(*(json.loads(open(p).read()) for p in sys.argv[1:])),indent=2))
