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
    grader.REF["h"]=["bright(pixels,$cutoff):u8->u32=pixels>cutoff","low(!o,x):u16:=x%256",
        "cross(b,a):u8->u64=a*b+1","replace($fill,old,!dst):u32:=fill","u64=x==0"]
    grader.REF["i"]=["distance(x,y):u16->u64=x^y","mul(!o,x,$k):u32:=x*k",
        "keep(left,right):u64=right","small($k,v):u8->u16=v<=k",":=x^17"]
    grader.ORACLE["h"]=[lambda x,k:int(x>k),lambda x:x%256,lambda b,a:a*b+1,lambda k,x:k]
    grader.ORACLE["i"]=[lambda x,y:x^y,lambda x,k:x*k,lambda a,b:b,lambda k,v:int(v<=k)]
    guides={"examples":HERE/"skill.md","short":HERE.parent/"followup/short.md","base":HERE.parent/"base.md"}
    answers=json.loads((HERE/"answers.json").read_text())
    rows,parts={},dict(setup=SETUP)
    for i,arm in enumerate("examples base short examples base short".split()):
        slot=str(i+1)
        ack,src=answers[slot]
        guide=guides[arm].read_text()
        parts[slot+"g"]=guide
        parts[slot+"p"]=PREFIX+guide+TASK
        parts[slot+"s"]=src if isinstance(src,str) else ""
        parts[slot+"a"]=ack if isinstance(ack,str) else ""
        lines=src.splitlines() if isinstance(src,str) else []
        results=["packet"]*10
        if len(lines)==10:
            f=grader.grade("\n".join(lines[:4]+[lines[8]]),arm,"h",d)
            g=grader.grade("\n".join(lines[4:8]+[lines[9]]),arm,"i",d)
            results=f[:4]+g[:4]+[f[4],g[4]]
        rows[slot]=dict(model="sol" if i%2 else "astra",arm=arm,results=results,correct=results.count("pass"))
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
