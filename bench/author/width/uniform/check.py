"""Reproduce the two-message exercise with the pinned baseline grader."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import check as grader

SETUP="Stand by for the user's next task. Do not use any tools. Reply READY."
PREFIX="The user resumed work. No tools, files or delegation.\n"
TASK=(HERE/"task.txt").read_text()


def run(d):
    archive=sp.check_output(["git","archive",grader.BASE,"rill","compiler"],cwd=grader.ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    sys.path.insert(0,str(d/"compiler"))
    grader.REF["f"]=["dark($k,p):u8->u32=p<k","tint(!o,x,$k):u8:=x+k",
        "cost(units,price):u16->u64=units*price","assign(v,$step,!dst):u16:=step","u64=x"]
    grader.REF["g"]=["err(a,b):u32->u64=(a-b)*(a-b)","swap(!o,b,a):u64:=b^a",
        "high(data,$limit):u8->u64=data>=limit","odd(x):u32=x%2",":=x/3"]
    grader.ORACLE["f"]=[lambda k,p:int(p<k),lambda x,k:x+k,lambda x,y:x*y,lambda v,s:s]
    grader.ORACLE["g"]=[lambda a,b:(a-b)**2,lambda b,a:b^a,lambda x,k:int(x>=k),lambda x:x%2]
    answers=json.loads((HERE/"answers.json").read_text())
    rows,parts={},dict(setup=SETUP)
    for i,arm in enumerate("uniform short uniform short".split()):
        slot=str(i+1)
        ack,src=answers[slot]
        guide=(HERE/"skill.md" if arm=="uniform" else HERE.parent/"followup/short.md").read_text()
        parts[slot+"g"]=guide
        parts[slot+"p"]=PREFIX+guide+TASK
        parts[slot+"s"]=src if isinstance(src,str) else ""
        parts[slot+"a"]=ack if isinstance(ack,str) else ""
        lines=src.splitlines() if isinstance(src,str) else []
        results=["packet"]*10
        if len(lines)==10:
            f=grader.grade("\n".join(lines[:4]+[lines[8]]),arm,"f",d)
            g=grader.grade("\n".join(lines[4:8]+[lines[9]]),arm,"g",d)
            results=f[:4]+g[:4]+[f[4],g[4]]
        rows[slot]=dict(model="sol" if i in (0,3) else "astra",arm=arm,results=results,correct=results.count("pass"))
    for enc,counts in grader.tokens(parts).items():
        for slot,row in rows.items():
            ack,src=answers[slot]
            setup=counts["setup"]+(counts[slot+"a"] if isinstance(ack,str) else ack[enc])
            source=counts[slot+"s"] if isinstance(src,str) else src[enc]
            prompt=counts[slot+"p"]
            row[enc]=dict(skill=counts[slot+"g"],setup=setup,prompt=prompt,reply=source,total=setup+prompt+source)
    return rows


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
