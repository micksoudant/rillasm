"""Count all visible protocol fields, including commands and failed submissions."""
from itertools import product
import json
from pathlib import Path
from statistics import median
import subprocess as sp
import sys
from study import ASSIGN,MODES,HERE,BRIEFS,digest

JS="""const t=require('js-tiktoken'),texts=JSON.parse(require('fs').readFileSync(0,'utf8'))
console.log(JSON.stringify(Object.fromEntries(['o200k_base','cl100k_base'].map(k=>{
    const enc=t.getEncoding(k);return [k,texts.map(s=>enc.encode(s,[],[]).length)]}))))"""


def metrics(rows,scores,*,extras=None,ASSIGN=ASSIGN,MODES=MODES,HERE=HERE,BRIEFS=BRIEFS):
    if rows.keys()!=scores.keys() or rows.keys()!=ASSIGN.keys():
        raise ValueError("coverage")
    parts={}
    outcome={}
    for key,events in rows.items():
        p=parts[key]=dict(instruction=[(HERE/"instructions.txt").read_text()],commands=[],packet=[],brief=[],
                          feedback=[],references=[],payload=[],closing=["done"],final=[])
        if extras and key in extras:
            p["instruction"].extend(extras[key])
        for e in events:
            p["commands"].append(e["cmd"])
            for name in ("packet","brief","payload","feedback"):
                if name in e:
                    p["references" if name=="feedback" and e["cmd"].startswith("./ref") else name].append(e[name])
        drafts=list(zip([e for e in events if e["cmd"]=="./put"],scores[key],strict=True))
        if any(e["task"]!=s["task"] or digest(e["source"])!=s["source"] for e,s in drafts):
            raise ValueError(key)
        first=[]
        last=[]
        times=[]
        for i in range(1,len(BRIEFS)+1):
            pairs=[(e,s) for e,s in drafts if e["task"]==i]
            first.append(bool(pairs and pairs[0][1]["passed"]))
            last.append(bool(pairs and pairs[-1][1]["passed"]))
            times.append(next((e["elapsed_ms"] for e,s in pairs if s["passed"]),None))
            p["final"].append(pairs[-1][0]["source"] if pairs else "")
        outcome[key]=dict(invalid=sum(not e["valid"] for e,s in drafts),first=first,last=last,attempts=len(drafts),failed=sum(not s["passed"] for e,s in drafts),
                          elapsed_ms=events[-1]["elapsed_ms"],first_correct_ms=times)
    strings=list(dict.fromkeys(t for p in parts.values() for g in p.values() for t in g))
    encodings=json.loads(sp.check_output(["node","-e",JS],input=json.dumps(strings).encode()))
    report=dict(outcome=outcome)
    for enc,values in encodings.items():
        lengths=dict(zip(strings,values,strict=True))
        authors={}
        for key,p in parts.items():
            items={k:sum(lengths[t] for t in ts) for k,ts in p.items() if k!="final"}
            authors[key]=dict(parts=items,total=sum(items.values()),final=[lengths[t] for t in p["final"]])
        groups={}
        samples={}
        for mode in MODES:
            keys=[k for k,m in ASSIGN.items() if m==mode]
            def rate(ids):
                n=sum(sum(outcome[k]["last"]) for k in ids)
                return sum(authors[k]["total"] for k in ids)/n if n else None
            samples[mode]=[rate(ids) for ids in product(keys,repeat=len(keys))]
            groups[mode]=dict(total=sum(authors[k]["total"] for k in keys),
                 first=sum(sum(outcome[k]["first"]) for k in keys),
                 final=sum(sum(outcome[k]["last"]) for k in keys),
                 chains=sum(all(outcome[k]["last"][:2]) for k in keys),
                 attempts=sum(outcome[k]["attempts"] for k in keys),
                 final_source=sum(sum(authors[k]["final"]) for k in keys),
                 elapsed_ms=median(outcome[k]["elapsed_ms"] for k in keys),per_correct=rate(keys))
        contrasts={}
        for mode in (m for m in MODES if m!="short"):
            a,b=(groups[m]["per_correct"] for m in ("short",mode))
            vals=sorted(1-x/y for x,y in product(samples["short"],samples[mode]) if x and y)
            contrasts[mode]=dict(saving=1-a/b if a and b else None,defined=len(vals),
                                 interval=[vals[int(q*(len(vals)-1))] for q in (.025,.975)] if vals else None)
        report[enc]=dict(authors=authors,groups=groups,contrasts=contrasts)
    return report


if __name__=="__main__":
    print(json.dumps(metrics(*(json.loads(Path(p).read_bytes()) for p in sys.argv[1:])),indent=2))
