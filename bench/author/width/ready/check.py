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
    grader.REF["e"]=["equal($k,t):u8->u16=t==k","mix(!o,x,y):u8:=x^y","diff(b,a):u32=b-a"]
    grader.ORACLE["e"]=[lambda k,t:int(t==k),lambda x,y:x^y,lambda b,a:b-a]
    answers=json.loads((HERE/"answers.json").read_text())
    rows,parts={},dict(setup=SETUP)
    for i,arm in enumerate("base group short base group short".split()):
        slot=str(i+1)
        ack,src=answers[slot]
        guide=((HERE.parent if arm=="base" else HERE.parent/"followup")/(arm+".md")).read_text()
        parts[slot+"p"]=PREFIX+guide+TASK
        parts[slot+"s"]=src if isinstance(src,str) else ""
        parts[slot+"a"]=ack if isinstance(ack,str) else ""
        lines=src.splitlines() if isinstance(src,str) else []
        results=["packet"]*8
        if len(lines)==8:
            results=grader.grade("\n".join(lines[:5]),arm,"d",d)
            results+=grader.grade("\n".join(lines[5:]),arm,"e",d)
        rows[slot]=dict(model="sol" if i%2 else "astra",arm=arm,results=results,correct=results.count("pass"))
    for enc,counts in grader.tokens(parts).items():
        for slot,row in rows.items():
            ack,src=answers[slot]
            setup=counts["setup"]+(counts[slot+"a"] if isinstance(ack,str) else ack[enc])
            source=counts[slot+"s"] if isinstance(src,str) else src[enc]
            prompt=counts[slot+"p"]
            row[enc]=dict(setup=setup,prompt=prompt,reply=source,total=setup+prompt+source)
    return rows


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
