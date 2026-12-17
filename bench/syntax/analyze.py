"""Recompute pilot contrasts and separate the off-protocol sensitivity."""
import itertools
import json
import subprocess as sp
from trial import HERE, order
from native import score


def read(name):
    return json.loads((HERE/(name+".json")).read_bytes())


def counts(texts):
    js="""const tok=require("js-tiktoken"),s=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const out={}; for(const key of ["o200k_base","cl100k_base"]){
      const enc=tok.getEncoding(key);out[key]=s.map(x=>enc.encode(x).length)}
    console.log(JSON.stringify(out))"""
    return json.loads(sp.check_output(["node","-e",js],input=json.dumps(texts).encode()))


def cost(rows):
    n=sum(r["final"] for r in rows)
    return sum(r["total"] for r in rows)/n if n else float("inf")


def savings(rows,control):
    return 100*(1-cost(rows)/cost(control))


def interval(rows,control):
    samples=sorted(savings(x,y) for x in itertools.product(rows,repeat=3)
                   for y in itertools.product(control,repeat=3))
    assert len(samples)==729
    # Failed all-three draws have -infinity savings, retained in the ranks.
    bounds=[samples[int((len(samples)-1)*q)] for q in (.025,.975)]
    return [v if v!=float("-inf") else None for v in bounds]


def analyze(phase):
    raw=read(phase)
    data=read(phase+"-metrics")
    lines={}
    for k,row in raw.items():
        for event in row["events"]:
            for task,s in zip(order(row["block"]),event["payload"].splitlines(keepends=True),strict=True):
                kind=("edit" if (task==6 if phase=="A" else task<3) else "new")
                lines.setdefault((k,kind),[]).append(s)
    texts=sorted(set(s for group in lines.values() for s in group))
    answer={}
    for enc,ns in counts(texts).items():
        by_text=dict(zip(texts,ns,strict=True))
        authors=data[enc]["authors"]
        def group(key):
            return {k:r for k,r in authors.items() if r["model"]+"-"+r["mode"]==key}
        def drop(g,i):
            for k,r in g.items():
                events=raw[k]["events"]
                credit=events and events[-1]["score"]["ok"][order(r["block"]).index(i)]
                yield dict(r,final=r["final"]-int(bool(credit)))
        out=answer[enc]={}
        for key in data[enc]["groups"]:
            g=group(key)
            ref=group(key.split("-")[0]+"-ordinary")
            a,b=list(g.values()),list(ref.values())
            assert len(a)==len(b)==3
            loo=[savings(list(drop(g,i)),list(drop(ref,i))) for i in range(7)]
            out[key]=dict(saving=savings(a,b),interval=interval(a,b),drop_range=[min(loo),max(loo)],
                lines={kind:sum(by_text[s] for k in g for s in lines.get((k,kind),[]))
                       for kind in ("new","edit")},
                sections={name:sum(row["parts"][name] for row in a) for name in a[0]["parts"]})
    return answer


def exception():
    messages=read("deviation")["01"]
    row=read("A")["01"]
    assert row["events"]==[]
    src=messages[1].split(": ",1)[1].split(". Assume")[0].replace("; ","\n")+"\n"
    check=score("A",order(row["block"]),row["mode"],src)
    assert all(check["ok"])
    out=dict(offline=check,costs={})
    for enc,ns in counts([*messages,src,"./put","ok\n","done"]).items():
        g=read("A-metrics")[enc]["groups"]["sol-grouped"]
        extra=sum(ns[:3])-ns[-1]
        out["costs"][enc]=dict(extra=extra,with_messages_per_correct=(g["total"]+extra)/14,
           hypothetical_submitted_per_correct=(g["total"]+sum(ns[3:6]))/21)
    return out


if __name__=="__main__":
    print(json.dumps(dict(A=analyze("A"),B=analyze("B"),deviation=exception()),indent=2,allow_nan=False))
