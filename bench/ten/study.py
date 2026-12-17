"""Public runner and independent replay for frozen submissions."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess as sp
import sys
import tempfile
import time
from spec import repo,tasks,files,packet,MODES,OLD,REFERENCE,cases,DENSE
from language import Error

here=Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()

def compile_app(mode,i,source,d,arm=False):
    exe=d/"app"
    try:
        sources=files(mode,i,source)
    except (ValueError,SyntaxError,RecursionError) as e:
        raise ValueError(str(e)) from None
    for name,s in sources.items():
        (d/name).write_text(s)
    if mode=="rust":
        cmd=["rustc","--edition=2021","-O","-C","linker-features=-lld","main.rs","-o",exe]
    elif mode=="go":
        cmd=["go","build","-o",exe,*sources]
    else:
        root=Path(os.environ["OLD"]) if mode=="old" else repo
        cmd=[root/"rill","build","main.rill","--target","aarch64" if arm else "x86-64","-o",exe]
    try:
        p=sp.run(cmd,cwd=d,capture_output=True,timeout=60)
    except sp.TimeoutExpired:
        raise ValueError("build timeout") from None
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace").strip().replace(str(d),"PACKET")[:500])
    return exe

def judge(exe,i,group,arm=False):
    args=(["qemu-aarch64-static"] if arm else [])+[exe]
    for j,(data,expected) in enumerate(cases(i,group)):
        try:
            p=sp.run(args,input=data,capture_output=True,cwd=exe.parent,timeout=5)
        except sp.TimeoutExpired:
            return f"{group} {j} timeout"
        if p.returncode or p.stdout!=expected:
            msg=f"{group} {j} exit {p.returncode}"
            if group=="public":
                msg+=f" input {data[:48]!r} expected {expected[:80]!r} got {p.stdout[:80]!r}"
            return msg
    return ""

def attempt(mode,i,source,hidden=False,arm=False):
    row=dict(source=source,compiled=False,public=False)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        start=time.perf_counter_ns()
        try:
            exe=compile_app(mode,i,source,d,arm)
        except ValueError as e:
            row.update(feedback=str(e) or "build failed")
        else:
            row.update(compiled=True)
        row["ms"]=(time.perf_counter_ns()-start)/1e6
        if row["compiled"]:
            error=judge(exe,i,"public",arm)
            row.update(public=not error,feedback=error or "ok")
            if hidden and not error:
                failure=judge(exe,i,"hidden",arm) or judge(exe,i,"speed",arm)
                if failure: row["failure"]=failure
        if hidden:
            row["hidden"]=row["public"] and "failure" not in row
    row["feedback"]=f"@@{i} "+row["feedback"]+"\n"
    return row

def authors():
    for block in range(3):
        for j,mode in enumerate(MODES):
            yield f"{block+1}{chr(97+j)}",mode,block

def prepare(root):
    import shlex
    env={k:os.environ[k] for k in ("PATH","LD_LIBRARY_PATH","GOAMD64","GOPROXY","GOTELEMETRY","GOTOOLCHAIN","GOCACHE","OLD") if k in os.environ}
    for key,mode,block in authors():
        d=root/key
        d.mkdir(parents=True)
        for action in ("read","submit"):
            f=d/action
            f.write_text("#!/bin/sh\n"+''.join(f"export {k}={shlex.quote(v)}\n" for k,v in env.items())+
                         "exec python3 -B "+shlex.quote(str(here/"study.py"))+f" {action} {key}\n")
            f.chmod(0o700)

def live(action,key):
    if Path.cwd().name!=key: raise ValueError("bad packet")
    _,mode,block=next(v for v in authors() if v[0]==key)
    event=Path("attempts.jsonl")
    if action=="read":
        text=packet(mode,block)
        with event.open("x") as f:
            f.write(json.dumps({"start":time.monotonic_ns(),"packet":text})+"\n")
        print(text,end="")
        return
    history=list(map(json.loads,event.read_text().splitlines()))
    chunks=re.split(r"^@@([0-9]+)[ \t]*\n",sys.stdin.read(),flags=re.M)
    if len(chunks)<3 or chunks[0].strip(): raise ValueError("Use @@N then newline then source")
    for raw,source in zip(chunks[1::2],chunks[2::2]):
        i=int(raw)
        if i not in tasks(mode,block) or sum(e.get("i")==i for e in history)>=8:
            raise ValueError("task unavailable")
        row=attempt(mode,i,source)
        row.update(i=i,elapsed_ms=(time.monotonic_ns()-history[0]["start"])/1e6)
        with event.open("a") as f: f.write(json.dumps(row)+"\n")
        history.append(row)
        print(row["feedback"],end="",flush=True)

def collect(root):
    result=[]
    for key,mode,block in authors():
        events=list(map(json.loads,(root/key/"attempts.jsonl").read_text().splitlines()))
        if events[0]["packet"]!=packet(mode,block): raise ValueError(key)
        row=dict(id=key,mode=mode,packet=events[0]["packet"],tasks={str(i):[] for i in tasks(mode,block)})
        for e in events[1:]:
            a=row["tasks"][str(e.pop("i"))]
            a.append(e)
            if len(a)>8: raise ValueError("budget")
        result.append(row)
    return result

def score(rows,arm=False):
    for row in rows:
        mode=row["mode"]
        if arm and mode in ("old","go","rust"): continue
        for num,entries in row["tasks"].items():
            for e in entries:
                a=attempt(mode,int(num),e["source"],True,arm)
                if any(a[k]!=e[k] for k in ("compiled","public")):
                    raise ValueError((row["id"],num,a))
                if arm:
                    if a["hidden"]!=e["hidden"]: raise ValueError(("arm",row["id"],num,a))
                    e["arm"]=a["hidden"]
                else:
                    e.update({k:v for k,v in a.items() if k in ("hidden","failure")})
        print(row["id"],"arm" if arm else "native",file=sys.stderr,flush=True)
    return rows

if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd in ("read","submit"): live(cmd,sys.argv[2])
    elif cmd=="prepare": prepare(Path(sys.argv[2]).resolve())
    elif cmd=="collect": print(json.dumps(collect(Path(sys.argv[2])),ensure_ascii=False,indent=2))
    elif cmd in ("score","arm"):
        data=json.loads(Path(sys.argv[2]).read_text())
        print(json.dumps(score(data,cmd=="arm"),ensure_ascii=False,indent=2))
