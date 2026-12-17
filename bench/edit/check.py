"""Replay visible messages and check completed transactions against independent C callers."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE.parent/"peers"),str(ROOT/"compiler")]
from compare import tokens
from core import parse

SETUP="Stand by for the user's next task. Do not use any tools. Reply READY."
ORDER=[("Astra","full"),("Sol","key"),("Astra","key"),("Sol","full")]
PHASES=("setup","handoff","second","repair")
TARGETS=("portable","x86-64","avx2","aarch64")


def accepted(folder,d,index,base,dest,cache):
    def run(*cmd):
        return sp.check_output(cmd,cwd=d)
    header=run("./rill","header",base)
    assert header==run("./rill","header",dest)
    (d/"api.h").write_bytes(header)
    funcs=parse((d/dest).read_text())
    asm={t:run("./rill","asm",dest,"--target",t) for t in TARGETS}
    for t in TARGETS[:-1]:
        (d/"actual.s").write_bytes(asm[t])
        run("gcc","-O2","-I.",f"-DROUND={index}",folder/"oracle.c","actual.s","-o","caller")
        run("./caller")
    previous=cache.setdefault(index,(funcs,asm))
    return dict(same_ir=previous[0]==funcs,same_assembly=[t for t in TARGETS if asm[t]==previous[1][t]])


def session(folder,d,slot,answers,cache):
    pilot=folder==HERE
    model,arm=ORDER[slot]
    target="quant" if pilot else "split"
    def read(name):
        return (folder/name).read_text()
    for path in folder.glob("*.rk"):
        shutil.copy(path,d)
    record=[]
    base="start.rk"
    for i,(phase,answer) in enumerate(zip(PHASES[:2] if folder.name=="mixed" else PHASES,answers,strict=True)):
        cmds=[]
        def call(*args,data=None):
            cmds.append(["./rill",*args])
            return sp.run(cmds[-1],input=data,cwd=d,text=True,capture_output=True)
        if i==0:
            record.append(dict(phase=phase,prompt=SETUP,answer=answer,commands=[],receipt="",correct=0))
            continue
        key=arm=="key" and not (pilot and slot==2 and i==3)
        dest=("","next.rk","last.rk","two.rk")[i]
        if i==3:
            base="one.rk"
        before=(d/base).read_bytes()
        def submit(name,body):
            if key:
                flags=["--only",target] if i==3 else []
                return call("edit",base,*flags,"-o",name,data=body)
            (d/name).write_text(body)
            return call("check",name,"--against",base)
        if i==1:
            prompt=(HERE/(arm+".txt")).read_text()+read("first.txt")
            assert call("sig",base).stdout==read("first.txt").split("\n",1)[1].split("Replace all")[0]
        if i==2:
            prompt=read("second.txt")
        if i==3:
            prompt=read("third.txt")
            assert call("sig",base).stdout==prompt.split("\n",1)[1]
            fault=read("fault.txt" if key else "fault.rk")
            rejected=submit(dest if key else "fault.rk",fault)
            assert rejected.returncode==1 and " E_DIVISOR " in rejected.stderr
            prompt+=fault+rejected.stderr+("Return the expression only.\n" if key else
                                          "Return the complete declaration only.\n")
        row=dict(phase=phase,prompt=prompt,answer=answer,commands=cmds,correct=0,receipt="")
        record.append(row)
        if not isinstance(answer,str):
            row["status"]="unrelated response, private text omitted"
            continue
        result=submit(dest,answer)
        assert before==(d/base).read_bytes()
        if result.returncode:
            assert result.returncode==1 and (not key or not (d/dest).exists())
            row["receipt"]=result.stderr
            continue
        n=1 if i==3 else 6 if folder.name=="mixed" else 5
        assert len(answer.splitlines())==n
        if key and i!=3:
            assert {line.split()[0] for line in answer.splitlines()}=={f.name for f in parse(before.decode())}
        row.update(accepted(folder,d,i,base,dest,cache),correct=n,receipt="ok\n")
        base=dest
    return dict(model=model,arm=arm,rounds=record,correct=sum(r["correct"] for r in record))


def bill(study):
    strings={}
    for s,session in enumerate(study):
        for row in session["rounds"]:
            prefix=f'{s}/{row["phase"]}/'
            for name in ("prompt","answer","receipt"):
                if isinstance(row[name],str):
                    strings[prefix+name]=row[name]
            for j,cmd in enumerate(row["commands"]):
                strings[prefix+str(j)]=" ".join(cmd)
    for enc,counts in tokens(strings).items():
        for s,session in enumerate(study):
            author=host=replies=0
            for row in session["rounds"]:
                prefix=f'{s}/{row["phase"]}/'
                reply=counts[prefix+"answer"] if isinstance(row["answer"],str) else row["answer"][enc]
                visible=counts[prefix+"prompt"]+reply
                extra=counts[prefix+"receipt"]+sum(counts[prefix+str(j)] for j in range(len(row["commands"])))
                row[enc]=dict(answer=reply,author=visible,host=extra,total=visible+extra)
                author+=visible
                host+=extra
                if row["phase"]!="setup":
                    replies+=reply
            n=session["correct"]
            session[enc]=dict(replies=replies,author=author,total=author+host,
                per_edit=round(author/n,2) if n else None,
                total_per_edit=round((author+host)/n,2) if n else None)


def replay(folder):
    cache={}
    rows=[]
    answers=json.loads((folder/"answers.json").read_text())
    assert len(answers)==4
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        # Reproduce the original parser for the pilot, before min/max existed.
        if folder==HERE:
            shutil.copytree(ROOT/"compiler",work/"compiler",ignore=shutil.ignore_patterns("__pycache__"))
            (work/"compiler/core.py").write_bytes(sp.check_output(
                ["git","show","6ad0993:compiler/core.py"],cwd=ROOT))
            shutil.copy(ROOT/"rill",work)
        for i,reply in enumerate(answers):
            d=work/str(i)
            d.mkdir()
            (d/"rill").symlink_to((work if folder==HERE else ROOT)/"rill")
            rows.append(session(folder,d,i,reply,cache))
    bill(rows)
    for r in rows:
        print(folder.name,r["model"],r["arm"],r["correct"],r["o200k_base"],r["cl100k_base"])
    return rows


if __name__=="__main__":
    for packet in (HERE,HERE/"transfer",HERE/"mixed"):
        result=replay(packet)
        path=packet/"results.json"
        if sys.argv[1:]==["--write"]:
            path.write_text(json.dumps(result,indent=2)+"\n")
        else:
            assert result==json.loads(path.read_text())
