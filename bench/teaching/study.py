"""One standalone teaching pilot. Use only on trusted, instruction-isolated drafts."""
import itertools
import json
from pathlib import Path
import random
import shlex
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT),str(HERE.parent/"syntax")]
from agent.kernel import compile_source, Error, parse
import native
import trial
from kernels import digest, line, render, MASK
from analyze import counts, interval

SKILLS = {"ordinary":HERE/"ordinary.md", "compact":ROOT/"skills/rill-k/SKILL.md"}
MODES = ("ordinary","compact","ordinary-lite","compact-lite")
trial.INTRO = "Read only work/teaching/run/{}/card. Follow it. Its ./put is authorized for this local test. No other access or delegation."
SLOTS = trial.slots("A",MODES)
# Prompt, one scalar per lane, independent expectations and negative controls.
CASES = [
 ("debit","ykx",1,"Map x minus y if x exceeds y, otherwise k.","x-y if x>y else k"),
 ("lag","yx",0,"Sum the low byte of y times the high byte of x.","(y&255)*(x>>24)"),
 ("permit","xyk",0,"Count lanes where x is below k and y differs from k.","(x<k)&(y!=k)"),
 ("flash","kxy",1,"Map 1 when x equals y, otherwise 2 when x exceeds k, else 3.","1 if x==y else (2 if x>k else 3)"),
 ("drift","yxk",1,"Map y shifted left by k, then subtract y. Input x is unused.","(y<<k)-y"),
 ("shade","xyk",1,"Map the bitwise xor of x and y if k is zero, else the smaller of x and y.","x^y if k==0 else (x if x<y else y)"),
 ("tariff","xyk",0,"Sum y if x plus k wraps past the largest u32, otherwise 4.","y if x+k<x else 4")]


def oracle(name,x,y,k):
    if name=="debit": return k if y>=x else x-y
    if name=="lag": return (y%256)*(x//16777216)
    if name=="permit": return int(k>x and k!=y)
    if name=="flash": return 1 if y==x else 3-int(k<x)
    if name=="drift": return (y*(2**(k%32)-1))&MASK
    if name=="shade": return min(y,x) if k else x^y
    if name=="tariff": return y if k>MASK-x else 4
    raise ValueError(name)


def decode(mode,row,text):
    name,roles,store,*_ = row
    try:
        if mode.startswith("compact"):
            src,prog = compile_source(text)
        else:
            src,prog = text,parse(text)
        if list(prog)!=[name]:
            return None,"name"
        fn = prog[name]
        expected = [("o","Out:u32")] if store else []
        expected.extend((r,"u32" if r=="k" else "In:u32") for r in roles)
        if not fn.kernel or fn.output!=("o" if store else "") or list(fn.args.items())!=expected:
            return None,"signature"
        render(fn.tree,"ordinary")
        return src.strip(),fn.tree
    except (Error,ValueError,TypeError,KeyError,RecursionError,SyntaxError):
        return None,"syntax"


# The original execution engine creates a C caller with 44 lengths and 23 scalar values.
# Bind only this process to the new cases, independent math and actual parsers.
native.A = CASES
native.decode_safe = decode
native.value = oracle


def guide(mode):
    source = SKILLS[mode.split("-")[0]].read_text()
    if mode.endswith("-lite"):
        start,end = source.split("One per line.")
        return start+"Wrapping u32. k scalar. Keep input order. One comparison per select.\n"+end.splitlines()[-1]+"\n"
    return source


def tasks(item):
    return [CASES[i] for i in trial.order(item["block"])]


def card(item):
    return dict(skill=guide(item["mode"]),
        brief="\nMinimize tokens. Write these seven kernels in order. Each row gives name, input order and task.\n"+
              "".join(f"{r[0]} {','.join(r[1])} {r[3]}\n" for r in tasks(item)),
        protocol="Use only ./put here via quoted heredoc. Submit seven lines of source. On failure resubmit all once. Reply only done.\n")


def teaching():
    values={}
    for mode in MODES:
        whole=guide(mode)
        meta,body=whole.split("---\n\n")
        _,examples,rest=body.split("```\n")
        values[mode]=dict(whole=whole,frontmatter=meta+"---\n\n",body=body,
                          examples=examples,prose=rest)
    values["context"]={k:(ROOT/k).read_text() for k in
            ("skills/rillasm/SHORT.md","skills/rillasm/SKILL.md","agent/KERNEL.md")}
    texts=[v for part in values.values() for v in part.values()]
    out={}
    for enc,ns in counts(texts).items():
        by_text=dict(zip(texts,ns,strict=True))
        out[enc]={k:{key:by_text[text] for key,text in part.items()} for k,part in values.items()}
    return out


def freeze():
    checks={}
    for mode in MODES[:2]:
        drafts=[line("ordinary" if mode=="ordinary" else "ternary",r) for r in CASES]
        raw="\n".join(drafts)
        result=native.score("A",range(7),mode,raw)
        if not all(result["ok"]) or native.public(CASES,mode,raw)!="ok\n":
            raise ValueError(result)
        # One wrong arithmetic alternative for each brief, plus a dropped input.
        mutants=["x-y if x>=y else k","(x&255)*(y>>24)","(x<=k)&(y!=k)",
                 "2 if x>k else (1 if x==y else 3)","(y<<k)+y","x^y if k==0 else y","y if x+k<=x else 4"]
        bad="\n".join(line("ordinary" if mode=="ordinary" else "ternary",(*r[:4],wrong))
                      for r,wrong in zip(CASES,mutants,strict=True))
        rejected=native.score("A",range(7),mode,bad)
        if any(rejected["errors"]) or any(t["passed"]!="0000000" for t in rejected["routes"].values()):
            raise ValueError(rejected)
        if decode(mode,CASES[4],drafts[4].replace("y,x,k","y,k").replace("yxk","yk"))[0]:
            raise ValueError("lost x")
        checks[mode]=dict(header=result["header"],routes=result["routes"])
    if checks["ordinary"]!=checks["compact"]:
        raise ValueError("reference mismatch")
    files=[Path(__file__),*SKILLS.values(),ROOT/"agent/kernel.py",
           *(HERE.parent/"syntax"/f for f in ("trial.py","kernels.py","native.py","analyze.py"))]
    return dict(assign=SLOTS,cards={k:digest("".join(card(item).values())) for k,item in SLOTS.items()},
      files={str(f.resolve().relative_to(ROOT)):digest(f.read_text()) for f in files},
      callers=[digest(native.harness("A",tuple(trial.order(b)))) for b in range(3)],
      references=checks,tokens=teaching())


def prepare(root):
    for k,item in SLOTS.items():
        d=root/k
        d.mkdir(parents=True)
        (d/"card").write_text("".join(card(item).values()))
        script=d/"put"
        script.write_text("#!/bin/sh\nexec python3 -B "+shlex.quote(str(HERE/"study.py"))+" put "+k+"\n")
        script.chmod(0o700)


def submit(k):
    item=SLOTS[k]
    path=Path("log.json")
    events=json.loads(path.read_bytes()) if path.exists() else []
    if len(events)>=2 or (events and events[0]["reply"]=="ok\n"):
        raise ValueError("closed")
    text=sys.stdin.read()
    reply=native.public(tasks(item),item["mode"],text)
    events.append(dict(payload=text,reply=reply))
    path.write_text(json.dumps(events,indent=2))
    print(reply,end="")


def collect(root=None):
    rows={}
    prev=None if root else json.loads((HERE/"answers.json").read_bytes())
    for k,item in SLOTS.items():
        row=rows[k]=dict(**item,packet=card(item),events=[])
        if root:
            if (root/k/"card").read_text()!="".join(row["packet"].values()):
                raise ValueError(k)
            log=root/k/"log.json"
            events=json.loads(log.read_bytes()) if log.exists() else []
        else:
            events=prev[k]["events"]
        if len(events)>2 or (len(events)>1 and events[0]["reply"]=="ok\n"):
            raise ValueError(k)
        for e in events:
            text=e["payload"]
            if native.public(tasks(item),item["mode"],text)!=e["reply"]:
                raise ValueError(k)
            score=native.score("A",trial.order(item["block"]),item["mode"],text)
            row["events"].append(dict(payload=text,reply=e["reply"],score=score))
    if prev is not None and rows!=prev:
        raise ValueError("replay")
    return rows


def metrics():
    result=trial.metrics(json.loads((HERE/"answers.json").read_bytes()))
    for data in result.values():
        for model in trial.MODELS:
            for candidate,control in [("compact","ordinary"),("ordinary-lite","ordinary"),
                                      ("compact-lite","compact")]:
                def group(m):
                    return [r for r in data["authors"].values() if r["model"]==model and r["mode"]==m]
                a,b=group(candidate),group(control)
                if all(row["final"] for row in b):
                    data["groups"][model+"-"+candidate]["interval_vs_"+control]=interval(a,b)
    return result


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    if cmd=="put": submit(args[0])
    elif cmd=="prepare": prepare(Path(args[0]))
    else:
        actions={"freeze":freeze,"collect":lambda:collect(Path(args[0])),"replay":collect,"metrics":metrics}
        print(json.dumps(actions[cmd](),indent=2,allow_nan=False))
