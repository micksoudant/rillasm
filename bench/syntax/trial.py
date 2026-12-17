"""Fresh notation trial. Only the assigned card and public put reply reach authors."""
import itertools
import json
from pathlib import Path
import random
import shlex
import subprocess as sp
import sys
from kernels import A,B,START,EXAMPLES,MODES,MODELS,HERE,digest,line,decode_safe
from native import public,score,harness
from probe import ast

INTRO="Read only work/decision/run/{}/card. Follow it. No other access or delegation."
COMMON="""Minimize tokens. One definition per line, no semicolons. Unsigned 32-bit lanes wrap, shifts mask by 31, comparisons give 0/1. Binary + - * ^ & | << >> < <= > >= == !=. Decimal constants. Parenthesize mixed infix operations (Python precedence). No indexing, comments or helpers.
"""
CARDS={
"ordinary":"Use def, return sum or store. Output o first for maps. Only scalar k has :u32. Select T if C else F.",
"braces":"Use fn, return sum or assign o. Output o first for maps. Only scalar k has :u32. Select C?T:F.",
"grouped":"Select T if C else F.",
"ternary":"Select C?T:F.",
"formula":"Select if(C,T,F).",
"postfix":"Space-separated postfix. x y - subtracts y from x. Select C T F ?. No parentheses.",
"prefix":"Parenthesized prefix. (- x y) subtracts y from x. Select (if C T F)."}
GROUP="List input letters together in order. Only k is scalar. = sums, := maps with implicit output o. "
END="""Submit seven lines in order to ./put in this folder via quoted heredoc. Only if reply differs from ok, resubmit all seven once. No other commands. Finish with only done.
"""


def slots(phase,modes):
    keys=list(itertools.product(MODELS,modes,range(3)))
    random.Random(273 if phase=="A" else 514).shuffle(keys)
    return {f"{i:02}":dict(model=m,mode=t,block=b) for i,(m,t,b) in enumerate(keys,1 if phase=="A" else 43)}


def order(block):
    return [(x+block*2)%7 for x in range(7)]


def rows(phase,entry):
    return [(A if phase=="A" else B)[i] for i in order(entry["block"])]


def packet(phase,entry,starter):
    mode=entry["mode"]
    guide=("" if mode in ("ordinary","braces") else GROUP)+CARDS[mode]+"\n"
    examples="".join(line(mode,r)+"\n" for r in EXAMPLES)
    brief="Preserve the exact input letters and order, including unused inputs.\n"
    brief+="".join(f"{r[0]} {r[1]} {r[3]}\n" for r in rows(phase,entry))
    return dict(rules=COMMON,guide=guide,examples=examples,
                starter="Starter\n"+starter.strip()+"\n",brief=brief,protocol=END)


def material(phase,entry,previous=None):
    if phase=="A":
        return line(entry["mode"],START)
    peer=next(item for item in previous.values() if
              item["model"]!=entry["model"] and item["block"]==entry["block"] and item["mode"]==entry["mode"])
    draft=peer["events"][-1] if peer["events"] else None
    if not draft or not all(draft["score"]["ok"]):
        return "".join(line(entry["mode"],r)+"\n" for r in rows("A",peer))
    return draft["payload"]


def manifest():
    out=dict(assignment=slots("A",MODES),packets={},controls={},oracles={},hashes={})
    for f in ("trial.py","kernels.py","native.py","../notation/probe.py"):
        out["hashes"][f]=digest((HERE/f).read_text())
    for slot,item in out["assignment"].items():
        parts=packet("A",item,material("A",item))
        out["packets"][slot]=digest("".join(parts.values()))
    for phase,rs in (("A",A),("B",B)):
        for b in range(3):
            out["oracles"][phase+str(b)]=digest(harness(phase,tuple(order(b))))
        expected=None
        trees=None
        for mode in MODES:
            drafts=[line(mode,r) for r in rs]
            if public(rs,mode,"\n".join(drafts))!="ok\n":
                raise ValueError(mode)
            ts=[ast.dump(decode_safe(mode,r,d)[1]) for r,d in zip(rs,drafts)]
            if trees is not None and ts!=trees:
                raise ValueError((phase,mode,ts))
            trees=ts
            result=score(phase,range(7),mode,"\n".join(drafts))
            pair=result["header"],result["routes"]
            if not all(result["ok"]) or (expected is not None and expected!=pair):
                raise ValueError((phase,mode,result))
            expected=pair
        out["controls"][phase]=dict(header=expected[0],routes=expected[1])
    # Negative controls for operand order, a dropped argument and a subtle edge case.
    for phase,rs,index,mutant in (("A",A,0,"x-3*y"),("A",A,2,"(x^y)<=k"),
                                  ("B",B,4,"(u+v)<=v"),("B",B,5,"(u<<16)|(v>>16)")):
        bad=[line("ordinary",r) for r in rs]
        bad[index]=line("ordinary",(*rs[index][:4],mutant))
        text="\n".join(bad)
        result=score(phase,range(7),"ordinary",text)
        if result["ok"][index] or any(t["passed"][index]!="0" for t in result["routes"].values()):
            raise ValueError(mutant)
        out["controls"][mutant]=public(rs,"ordinary",text)
    for mode in MODES:
        changed=line(mode,("mend","xk",1,"",A[-1][-1]))
        if decode_safe(mode,A[-1],changed)[0]:
            raise ValueError("lost operand "+mode)
    return out


def prepare(root,phase,modes,previous):
    for slot,item in slots(phase,modes).items():
        folder=root/slot
        folder.mkdir(parents=True)
        parts=packet(phase,item,material(phase,item,previous))
        (folder/"card").write_text("".join(parts.values()))
        script=folder/"put"
        script.write_text("#!/bin/sh\nexec python3 -B "+shlex.quote(str(HERE/"trial.py"))+
                          f" put {phase} {item['mode']} {item['block']}\n")
        script.chmod(0o700)


def submit(phase,mode,block):
    logs=Path("log.json")
    events=json.loads(logs.read_bytes()) if logs.exists() else []
    if len(events)>=2 or (events and events[-1]["reply"]=="ok\n"):
        raise ValueError("closed")
    text=sys.stdin.read()
    reply=public(rows(phase,dict(block=int(block))),mode,text)
    events.append(dict(payload=text,reply=reply))
    logs.write_text(json.dumps(events,indent=2))
    print(reply,end="")


def collect(root,phase,modes,previous,stored=None):
    out={}
    for slot,item in slots(phase,modes).items():
        parts=packet(phase,item,material(phase,item,previous))
        if stored is None:
            path=root/slot
            if (path/"card").read_text()!="".join(parts.values()):
                raise ValueError(slot)
            events=json.loads((path/"log.json").read_bytes()) if (path/"log.json").exists() else []
        else:
            events=stored[slot]["events"]
        if len(events)>2 or (len(events)>1 and events[0]["reply"]=="ok\n"):
            raise ValueError(slot+" attempts")
        out[slot]=dict(**item,packet=parts,events=[])
        for e in events:
            text=e["payload"]
            reply=public(rows(phase,item),item["mode"],text)
            if reply!=e["reply"]:
                raise ValueError(slot+" feedback")
            result=score(phase,order(item["block"]),item["mode"],text)
            out[slot]["events"].append(dict(payload=text,reply=reply,score=result))
    if stored is not None and out!=stored:
        raise ValueError("replay changed")
    return out


def metrics(data):
    fields={}
    for slot,row in data.items():
        events=row["events"]
        fields[slot]=dict(instruction=[INTRO.format(slot)],read=["cat card"],**{k:[s] for k,s in row["packet"].items()},
                          commands=["./put"]*len(events),payload=[e["payload"] for e in events],
                          replies=[e["reply"] for e in events],closing=["done"])
    texts=list(dict.fromkeys(t for f in fields.values() for g in f.values() for t in g))
    js="""const tok=require("js-tiktoken"),s=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const out={}; for(const key of ["o200k_base","cl100k_base"]){
      const enc=tok.getEncoding(key);out[key]=s.map(x=>enc.encode(x).length)}
    console.log(JSON.stringify(out))"""
    counts=json.loads(sp.check_output(["node","-e",js],input=json.dumps(texts).encode()))
    report={}
    for enc,ns in counts.items():
        lengths=dict(zip(texts,ns,strict=True))
        authors={}
        for slot,row in data.items():
            items={k:sum(lengths[t] for t in ts) for k,ts in fields[slot].items()}
            draft=row["events"]
            ok=[e["score"]["ok"] for e in draft] or [[False]*7]
            authors[slot]=dict(model=row["model"],mode=row["mode"],block=row["block"],
                total=sum(items.values()),parts=items,first=sum(ok[0]),final=sum(ok[-1]),attempts=len(draft),
                first_packet=int(all(ok[0])),final_packet=int(all(ok[-1])))
        groups={}
        for m in MODELS:
            for t in sorted(set(a["mode"] for a in authors.values())):
                cells=[a for a in authors.values() if a["model"]==m and a["mode"]==t]
                g=groups[m+"-"+t]={k:sum(a[k] for a in cells) for k in
                                      ("total","attempts","first","final","first_packet","final_packet")}
                g["payload"]=sum(a["parts"]["payload"] for a in cells)
                g["per_correct"]=g["total"]/g["final"] if g["final"] else None
        report[enc]=dict(authors=authors,groups=groups)
    return report


def select(data):
    groups=metrics(data)["o200k_base"]["groups"]
    def rank(t):
        values=[]
        for m in MODELS:
            a,b=groups[m+"-"+t],groups[m+"-ordinary"]
            if any(a[k]<b[k] for k in ("first","final","first_packet","final_packet")) or not a["final"]:
                return float("inf")
            values.append(a["per_correct"]/b["per_correct"] if b["final"] else a["per_correct"])
        return max(values)
    candidates=[m for m in MODES if m not in ("ordinary","grouped")]
    best=min(candidates,key=rank)
    return ("ordinary","grouped",best if rank(best)!=float("inf") else "ternary")


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    def read(name):
        return json.loads(Path(name).read_bytes())
    if cmd=="put":
        submit(*args)
        sys.exit()
    if cmd=="freeze":
        obj=manifest()
    elif cmd=="metrics":
        obj=metrics(read(args[0]))
    else:
        phase=args[0]
        prev=read(HERE/"A.json") if phase=="B" else None
        modes=select(prev) if prev else MODES
        if cmd=="prepare":
            prepare(Path(args[1]),phase,modes,prev)
            obj=slots(phase,modes)
        elif cmd=="replay":
            obj=collect(None,phase,modes,prev,read(HERE/(phase+".json")))
        elif cmd=="collect":
            obj=collect(Path(args[1]),phase,modes,prev)
        else:
            raise ValueError(cmd)
    print(json.dumps(obj,indent=2))
