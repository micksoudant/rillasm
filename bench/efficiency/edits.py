"""Measure fixed-header bodies and replay the recorded edit chains on trusted inputs."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

from profile import BENCH, counts, read
sys.path.insert(0,str(BENCH/"repair"))
import task
import spec

ROOT=BENCH.parent
BASE=Path(sys.argv[1]).resolve()
RILL=ROOT/"rill"


def cli(d,*args,src="",compiler=RILL):
    return sp.check_output([compiler,*args],input=src.encode(),cwd=d,timeout=60)


def apply(d,file,rev,text):
    cmd=["edit",file,"--name","solve","--apply",rev]
    reply=cli(d,*cmd,src=text).decode()
    if not reply.startswith("ok ") or not reply.split()[1].isdigit():
        raise ValueError(reply)
    return reply.split()[1],["rill "+" ".join(cmd),reply]


def check(d,files,cases):
    for name,value in files.items():
        if (d/name).read_bytes()!=value.encode():
            raise ValueError("unexpected source change")
    results={}
    for target in ("x86-64","aarch64"):
        args=("main.rill","--target",target)
        asm=cli(d,"asm",*args)
        if asm!=cli(d,"asm",*args,compiler=BASE/"rill"):
            raise ValueError("assembly drift")
        cli(d,"build",*args,"-o","out")
        cmd=["./out"]
        if target=="aarch64":
            cmd.insert(0,shutil.which("qemu-aarch64-static") or "qemu-aarch64")
        for data,expected in cases:
            p=sp.run(cmd,cwd=d,input=data,capture_output=True,timeout=30)
            if p.returncode or p.stdout!=expected or p.stderr:
                raise ValueError((target,len(data)))
        results[target]=dict(assembly=hashlib.sha256(asm).hexdigest(),passed=len(cases))
    return results


def install(d,files,filename="main.rill"):
    for name,value in files.items():
        (d/name).write_text(value)
    response=cli(d,"edit",filename,"--name","solve").decode()
    return response.splitlines()[0],["rill edit "+filename+" --name solve",response]


def replay(d):
    events=[]
    tests={}
    for row in read("ten/answers"):
        if row["mode"]!="plain":
            continue
        for key,drafts in sorted(row["tasks"].items(),key=lambda x:int(x[0])):
            i=int(key)
            if i in spec.CLI:
                continue
            draft,=drafts
            full=draft["source"]
            head,body=full.split(":\n",1)
            file="view.rill" if i==6 else "main.rill"
            rev,inspection=install(d,spec.files("plain",i,head+":\n pass\n"),file)
            _,traffic=apply(d,file,rev,body)
            events.append(("ten",full,body,inspection,traffic))
            cases=[case for group in ("public","hidden","speed") for case in spec.cases(i,group)]
            tests[f"ten/{row['id']}/{i}"]=check(d,spec.files("plain",i,full),cases)

    for author,row in read("repair/answers").items():
        if row["mode"]!="plain":
            continue
        name,seed=task.caller("plain",task.control("plain",0))
        rev,inspection=install(d,{name:seed})
        for edit in row["edits"]:
            rev,traffic=apply(d,name,rev,edit["payload"])
            events.append(("repair",edit["source"],edit["payload"],inspection,traffic))
            inspection=[]
            stage=edit["stage"]
            name,expected=task.caller("plain",edit["source"])
            cases=[case for group in ("public","hidden","speed") for case in task.cases(stage,group)]
            tests[f"repair/{author}/{stage}"]=check(d,{name:expected},cases)

    report=dict(checks=tests)
    length=counts(list(dict.fromkeys(t for _,a,b,c,e in events for t in (a,b,*c,*e))))
    for enc,n in length.items():
        stats={}
        for group,full,payload,inspect,apply_io in events:
            r=stats.setdefault(group,dict(events=0,full=0,payload=0,inspect=0,apply=0))
            r["events"]+=1
            r["full"]+=n[full]
            r["payload"]+=n[payload]
            r["inspect"]+=sum(n[s] for s in inspect)
            r["apply"]+=sum(n[s] for s in apply_io)
        report[enc]=stats
    return report


with tempfile.TemporaryDirectory() as tmp:
    print(json.dumps(replay(Path(tmp)),indent=2))
