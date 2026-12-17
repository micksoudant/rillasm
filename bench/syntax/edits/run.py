"""Separate pilot for known interfaces. Run as a standalone process."""
import ast
import itertools
import json
from pathlib import Path
import random
import shlex
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import native
import trial
from kernels import digest, MASK, decode_safe, render
from analyze import interval

# name, input order, map, change, existing body, expected body
CASES=[
 ("tint","xk",1,"Use the green byte (bits 8 to 15) instead of red. Keep the existing fallback.",
  "x>>16&255 if x>k else k>>3","x>>8&255 if x>k else k>>3"),
 ("mid","yx",1,"Round the average up instead of down, still without overflow.",
  "(x&y)+((x^y)>>1)","(x|y)-((x^y)>>1)"),
 ("gate","xyk",0,"Give ties between x and y a contribution of 7 regardless of k.",
  "x-y if y<k else y-x","7 if x==y else (x-y if y<k else y-x)"),
 ("splice","ykx",1,"Ignore k entirely. Use 31 in its place.",
  "(y<<k|x>>k)^5","(y<<31|x>>31)^5"),
 ("level","yxk",1,"When x is below k and y is zero return 9. Preserve every other case.",
  "k-x if x<k else y+2","(9 if y==0 else k-x) if x<k else y+2"),
 ("edge","xyk",0,"Change both strict thresholds to inclusive.",
  "(x>k)&(y<k)","(x>=k)&(y<=k)"),
 ("mix","yxk",1,"Exchange the two shift directions only.",
  "(y>>k)^(x<<y)","(y<<k)^(x>>y)")]
# Deliberately compact starter text. Keep precedence for infix, spell nested selects explicitly.
TERNARY={"tint":"x>k?x>>16&255:k>>3","gate":"y<k?x-y:y-x","level":"x<k?k-x:y+2"}
NAMES=("full","grouped","ternary","postfix")
keys=list(itertools.product(trial.MODELS,NAMES,range(3)))
random.Random(7335).shuffle(keys)
SLOTS={str(i):dict(model=m,mode=t,block=b) for i,(m,t,b) in enumerate(keys,101)}


def oracle(name,x,y,k):
    if name=="tint": return (x//256)%256 if k<x else k//8
    if name=="mid": return (x+y+1)//2
    if name=="gate": return 7 if x==y else ((x-y if k>y else y-x)&MASK)
    if name=="splice": return (y%2*2**31+x//2**31)^5
    if name=="level": return ((y+2)&MASK) if x>=k else (k-x if y else 9)
    if name=="edge": return int(y<=k<=x)
    if name=="mix": return ((y*2**(k%32))&MASK)^(x//2**(y%32))
    raise ValueError(name)


# Reuse exactly the original native caller and scoring contracts for a new family.
native.A=[(*r[:4],r[5]) for r in CASES]
native.value=oracle
base_vectors=native.vectors


def vectors():
    xs,ys,ks=base_vectors()
    # Dedicated equalities, red/green contrast and the average-overflow boundary.
    xs[-4:]=[0xAA5500,MASK,13,22]
    ys[-4:]=[0,MASK,13,0]
    return xs,ys,ks


native.vectors=vectors


def head(row):
    return row[0]+" "+row[1]+(":=" if row[2] else "=")


def mode(item):
    return "grouped" if item["mode"]=="full" else item["mode"]


def starter(ix,m):
    r=CASES[ix]
    expr=r[4]
    if m=="postfix":
        expr=render(ast.parse(expr,mode="eval").body,m)
    if m=="ternary":
        expr=TERNARY.get(r[0],expr)
    return head(r)+expr


def packet(item):
    m=mode(item)
    full=item["mode"]=="full"
    rule={"grouped":"Select T if C else F. Python precedence.",
          "ternary":"Select C?T:F. Parenthesize nested selects. Other operators use Python precedence.",
          "postfix":"Space-separated postfix. x y - subtracts y from x. Select C T F ?. No parentheses."}[m]
    example={"grouped":"b if a>b else a+1","ternary":"a>b?b:a+1","postfix":"a b > b a 1 + ?"}[m]
    return dict(rules="Minimize tokens. Edit revision 7. Preserve all behavior outside requested changes. Unsigned 32-bit lanes wrap, shifts mask by 31, comparisons give 0/1. Binary + - * ^ & | << >> < <= > >= == !=. Decimal constants. No indexing, comments or helpers.\n",
        guide=trial.GROUP+rule+"\n",
        examples="Example output line\n"+("cap ab:=" if full else "")+example+"\n",
        starter="".join(starter(i,m)+"  "+CASES[i][3]+"\n" for i in trial.order(item["block"])),
        protocol="Submit v7 on line one then seven "+("full definitions with unchanged signatures" if full else "expressions only without signatures")+" in order to ./put in this folder via quoted heredoc. Only if reply differs from ok, resubmit once. No other commands. Finish with only done.\n")


def material(item,text):
    lines=text.strip().splitlines()
    if len(lines)!=8 or lines[0]!="v7":
        return ""
    return "\n".join(("" if item["mode"]=="full" else head(CASES[i]))+s.strip()
                     for i,s in zip(trial.order(item["block"]),lines[1:]))+"\n"


def feedback(item,text):
    src=material(item,text)
    if not src:
        return "need v7 then seven lines\n"
    return native.public([native.A[i] for i in trial.order(item["block"])],mode(item),src)


def freeze():
    controls={}
    for m in NAMES[1:]:
        for i,r in enumerate(CASES):
            tree=decode_safe(m,native.A[i],starter(i,m))[1]
            assert not isinstance(tree,str),(r,m,tree)
            assert ast.dump(tree)==ast.dump(ast.parse(r[4],mode="eval").body)
        raw="\n".join(trial.line(m,row) for row in native.A)
        check=native.score("A",range(7),m,raw)
        assert all(check["ok"])
        controls[m]=(check["header"],check["routes"])
        assert controls[m]==controls["grouped"]
        unchanged=native.score("A",range(7),m,"\n".join(starter(i,m) for i in range(7)))
        assert all(v["passed"]=="0000000" for v in unchanged["routes"].values())
    assert all(not material(item,"v6\n"+"x\n"*7) for item in SLOTS.values())
    return dict(slots=SLOTS,cards={k:digest("".join(packet(v).values())) for k,v in SLOTS.items()},
      callers=[digest(native.harness("A",tuple(trial.order(i)))) for i in range(3)],
      controls=controls,files={n:digest((HERE/n).read_text()) for n in
                              ("run.py","../native.py","../trial.py","../kernels.py","../analyze.py")})


def prepare(root):
    for k,item in SLOTS.items():
        d=root/k
        d.mkdir()
        (d/"card").write_text("".join(packet(item).values()))
        script=d/"put"
        script.write_text("#!/bin/sh\nexec python3 -B "+shlex.quote(str(HERE/"run.py"))+" put "+k+"\n")
        script.chmod(0o700)


def submit(k):
    path=Path("log.json")
    events=json.loads(path.read_bytes()) if path.exists() else []
    if len(events)>=2 or (events and events[0]["reply"]=="ok\n"):
        raise ValueError("closed")
    text=sys.stdin.read()
    reply=feedback(SLOTS[k],text)
    events.append(dict(payload=text,reply=reply))
    path.write_text(json.dumps(events,indent=2))
    print(reply,end="")


def collect(root=None):
    rows={}
    previous=None if root else json.loads((HERE/"answers.json").read_bytes())
    for k,item in SLOTS.items():
        row=rows[k]=dict(**item,packet=packet(item),events=[])
        if root:
            path=root/k
            assert (path/"card").read_text()=="".join(row["packet"].values())
            log=path/"log.json"
            events=json.loads(log.read_bytes()) if log.exists() else []
        else:
            events=previous[k]["events"]
        assert len(events)<=2 and (len(events)<2 or events[0]["reply"]!="ok\n")
        for e in events:
            text=e["payload"]
            assert feedback(item,text)==e["reply"]
            score=native.score("A",trial.order(item["block"]),mode(item),material(item,text))
            row["events"].append(dict(payload=text,reply=e["reply"],score=score))
    if previous:
        assert rows==previous
    return rows


def metrics():
    result=trial.metrics(json.loads((HERE/"answers.json").read_bytes()))
    for data in result.values():
        for key,g in data["groups"].items():
            model,m=key.split("-")
            ref=model+("-full" if m=="grouped" else "-grouped")
            def authors(t):
                return [a for a in data["authors"].values() if a["model"]+"-"+a["mode"]==t]
            g["against"]=ref
            a,b=g["per_correct"],data["groups"][ref]["per_correct"]
            if a and b:
                g["saving"]=100*(1-a/b)
                if all(r["final"] for r in authors(ref)):
                    g["interval"]=interval(authors(key),authors(ref))
    return result


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    if cmd=="prepare": prepare(Path(args[0]))
    elif cmd=="put": submit(args[0])
    else:
        actions={"freeze":freeze,"collect":lambda:collect(Path(args[0])),"replay":collect,"metrics":metrics}
        print(json.dumps(actions[cmd](),indent=2,allow_nan=False))
