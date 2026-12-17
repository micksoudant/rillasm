"""Public feedback, all-attempt replay and control checks. Only run trusted submissions."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import time
from task import (ROOT,HERE,RILL,MODES,ASSIGN,LIMIT,CHANGE,caller,control,cases,packet,digest)
from language import Error

R=ROOT/"rill"


def build(mode,src,d,arm=False,nonce="",cache=False):
    exe=d/"app"
    exe.unlink(missing_ok=True)
    try:
        name,code=caller(mode,src)
    except (ValueError,Error,SyntaxError,RecursionError) as e:
        return "source: "+str(e)[:320]
    if nonce:
        code+=("#" if mode in RILL else "//")+nonce+"\n"
    if not (d/name).exists() or (d/name).read_text()!=code:
        (d/name).write_text(code)
    if mode=="rust":
        cmd=["rustc","--edition=2021","-O","-C","linker-features=-lld",
             "--error-format=short","--color=never",name,"-o","app"]
    elif mode=="go":
        cmd=["go","build","-o","app",name]
    else:
        cmd=[R,"build",name,"--json","--target","aarch64" if arm else "x86-64","-o","app"]
        if cache:
            cmd+=["--cache","cache"]
    p=sp.run(cmd,cwd=d,capture_output=True,text=True,timeout=60)
    if not p.returncode:
        if not exe.is_file():
            raise ValueError("no executable")
        return ""
    if mode in RILL:
        e=json.loads(p.stderr)["error"]
        msg=f"{e['file']}:{e['line']}:{e['column']} {e['code']} {e['message']} {e['hint']}"
    else:
        msg=next((line for line in p.stderr.splitlines() if name+":" in line),p.stderr or "compile failed")
    return msg.strip().replace(str(d),"TRIAL")[:320]


def judge(d,stage,group,arm=False):
    cmd=([shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if arm else [])+[d/"app"]
    for i,(data,want) in enumerate(cases(stage,group)):
        try:
            p=sp.run(cmd,cwd=d,input=data,capture_output=True,timeout=10)
        except sp.TimeoutExpired:
            return f"{group} {i} timeout"
        if p.returncode or p.stdout!=want:
            msg=f"{group} {i} exit {p.returncode}"
            if group=="public":
                msg+=f" input {list(data)} expected {list(want)} got {list(p.stdout[:24])}"
            return msg
    return ""


def layout(d):
    symbols=json.loads(sp.check_output([R,"symbols","main.rill"],cwd=d))["symbols"]
    f=symbols["solve"]
    if (set(symbols)!={"main","solve","Sample","Flag"} or f["returns"]!="void" or
        list(f["args"].items())!=[("a","Span[Sample]"),("f","Span[Flag]")] or
        f["layouts"]!={"a":"Sample","f":"Flag"} or f["export"] or f["kernel"]):
        raise ValueError("interface drift")
    for k,stride,offsets in [("Sample",1,{"value":0}),("Flag",2,{"tag":0,"weight":1})]:
        p=symbols[k]
        if p["stride"]!=stride or p["offsets"]!=offsets or p["fields"]!={x:"u8" for x in offsets}:
            raise ValueError("layout drift")


def patch(src,raw):
    if not raw.lstrip().startswith("["):
        return raw,True
    try:
        changes=json.loads(raw)
        if not isinstance(changes,list) or not changes:
            raise ValueError()
        new=src
        for pair in changes:
            if not isinstance(pair,list) or len(pair)!=2 or not all(isinstance(s,str) for s in pair):
                raise ValueError()
            old,value=pair
            if not old or new.count(old)!=1:
                raise ValueError()
            new=new.replace(old,value)
        new.encode()
        return new,True
    except (ValueError,RecursionError):
        return src,False


def attempt(mode,stage,src,valid,d):
    t=time.monotonic_ns()
    error=build(mode,src,d) if valid else "Invalid patch. Previous function retained."
    ms=(time.monotonic_ns()-t)/1e6
    msg=error or judge(d,stage,"public")
    next_stage=stage
    if not msg:
        next_stage+=1
        if stage==1:
            msg="Stage 1 ok.\n"+CHANGE+(judge(d,2,"public") or "Public examples match. Submit the updated function.")
        else:
            msg="done"
    return dict(compiled=not error,public=next_stage>stage,feedback=msg+"\n",ms=ms)


def prepare(root):
    env={k:os.environ[k] for k in ("PATH","LD_LIBRARY_PATH","GOAMD64","GOPROXY","GOTELEMETRY","GOTOOLCHAIN","GOCACHE") if k in os.environ}
    for key in ASSIGN:
        folder=root/key
        folder.mkdir(parents=True)
        for cmd in ("open","edit"):
            f=folder/cmd
            f.write_text("#!/bin/sh\n"+"".join(f"export {k}={shlex.quote(v)}\n" for k,v in env.items())+
                         "exec python3 -B "+shlex.quote(str(HERE/"study.py"))+f" {cmd} {key}\n")
            f.chmod(0o700)


def live(cmd,key):
    if Path.cwd().name!=key:
        raise ValueError(key)
    mode=ASSIGN[key]
    log=Path("attempts.jsonl")
    if cmd=="open":
        with tempfile.TemporaryDirectory() as tmp:
            t=time.monotonic_ns()
            error=build(mode,control(mode,0),Path(tmp))
            if not error:
                raise ValueError("starter unexpectedly accepted")
            ms=(time.monotonic_ns()-t)/1e6
        event=dict(packet=packet(mode),feedback=error+"\n",ms=ms,start=time.monotonic_ns())
        with log.open("x") as f:
            print(json.dumps(event),file=f)
        print(event["packet"]+event["feedback"],end="")
        return
    seed,*prior=map(json.loads,log.read_text().splitlines())
    stage=1+sum(e["public"] for e in prior)
    if stage>2 or len(prior)>=LIMIT:
        raise ValueError("edit budget exhausted")
    raw=sys.stdin.read()
    src,valid=patch(prior[-1]["source"] if prior else control(mode,0),raw)
    with tempfile.TemporaryDirectory() as tmp:
        result=attempt(mode,stage,src,valid,Path(tmp))
    result.update(stage=stage,payload=raw,source=src,valid=valid,elapsed_ms=(time.monotonic_ns()-seed["start"])/1e6)
    with log.open("a") as f:
        print(json.dumps(result),file=f)
    print(result["feedback"],end="")


def collect(root):
    rows={}
    for key,mode in ASSIGN.items():
        seed,*events=map(json.loads,(root/key/"attempts.jsonl").read_text().splitlines())
        seed.pop("start")
        rows[key]=dict(mode=mode,seed=seed,edits=events)
    return rows


def replay(rows):
    if rows.keys()!=ASSIGN.keys():
        raise ValueError("assignments")
    results={}
    for key,mode in ASSIGN.items():
        row=rows[key]
        stage=1
        src=control(mode,0)
        data=results[key]=[]
        with tempfile.TemporaryDirectory() as tmp:
            diag=build(mode,src,Path(tmp))
        if (row["mode"]!=mode or row["seed"]["packet"]!=packet(mode) or not diag or
                row["seed"]["feedback"]!=diag+"\n" or len(row["edits"])>LIMIT):
            raise ValueError(key)
        for e in row["edits"]:
            src,valid=patch(src,e["payload"])
            if stage>2 or (stage,src,valid)!=(e["stage"],e["source"],e["valid"]):
                raise ValueError((key,stage,"edit drift"))
            with tempfile.TemporaryDirectory() as tmp:
                d=Path(tmp)
                got=attempt(mode,stage,src,valid,d)
                if any(got[k]!=e[k] for k in ("compiled","public","feedback")):
                    raise ValueError((key,e,got))
                r=dict(stage=stage,source=digest(src),passed=False)
                if got["compiled"]:
                    if mode in RILL:
                        layout(d)
                    r["native"]={g:judge(d,stage,g) for g in ("public","hidden","speed")}
                    if mode in RILL:
                        err=build(mode,src,d,True)
                        if err: raise ValueError(err)
                        r["arm"]={g:judge(d,stage,g,True) for g in ("public","hidden","speed")}
                    r["passed"]=not any(r["native"].values()) and not any(r.get("arm",{}).values())
                data.append(r)
            if got["public"]:
                stage+=1
        print(key,[r["passed"] for r in data],file=sys.stderr)
    return results


def freeze():
    paths=[ROOT/"rill",ROOT/"agent/dense.py",ROOT/"bench/ten/spec.py",ROOT/"bench/ten/cases.py",
           ROOT/"bench/portfolio.py",ROOT/"bench/jpeg/rss.c",HERE/"instructions.txt",
           *sorted(HERE.glob("*.py")),*sorted((ROOT/"skills/rillasm/scripts").glob("*"))]
    tools={k:sp.check_output(v,text=True).splitlines()[0] for k,v in {
        "gcc":["gcc","-dumpfullversion"],"python":["python3","-V"],"go":["go","version"],"rust":["rustc","-V"],
        "arm":["aarch64-linux-gnu-gcc","-dumpfullversion"],"qemu":["qemu-aarch64-static","--version"],
        "tokens":["node","-p","require(require('path').join(require.resolve('js-tiktoken'),'../../package.json')).version"]}.items()}
    report=dict(baseline="5909303",tools=tools,assignments=ASSIGN,budget=LIMIT,
        files={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths if p.is_file()},
        fixtures={str(s):{g:[[digest(x),digest(y)] for x,y in cases(s,g)] for g in ("public","hidden","speed")}
                  for s in (1,2)},controls={},assembly={})
    for mode in MODES:
        row=report["controls"][mode]=dict(packet=digest(packet(mode)),sources=[],callers=[])
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for s in range(3):
                src=control(mode,s)
                row["sources"].append(digest(src))
                row["callers"].append(digest(caller(mode,src)[1]))
                if s==0:
                    row["diagnostic"]=build(mode,src,d)
                    if not row["diagnostic"]: raise ValueError("seed")
                    continue
                for arm in ([False,True] if mode in RILL else [False]):
                    err=build(mode,src,d,arm)
                    if err: raise ValueError((mode,s,err))
                    if mode in RILL:
                        layout(d)
                        target="aarch64" if arm else "x86-64"
                        h=digest(sp.check_output([R,"asm","main.rill","--target",target],cwd=d))
                        if report["assembly"].setdefault(f"{s}/{target}",h)!=h:
                            raise ValueError("assembly drift")
                    for g in ("public","hidden","speed"):
                        err=judge(d,s,g,arm)
                        if err: raise ValueError((mode,s,g,err))
                    if s==1 and not judge(d,2,"public",arm):
                        raise ValueError("stale implementation accepted")
        print(mode,"passed",file=sys.stderr)
    report["negative"]=negative()
    return report


def negative():
    src=control("plain",2)
    if patch(src,'[["t>255","t>1"],["missing","a"]]')!=(src,False):
        raise ValueError("partial edit")
    bad=patch(src,'[["a[i].value=u8(t)","a[i].value=missing"]]')[0]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        if not build("plain",bad,d) or not build("plain",src.replace("solve(a:","solve(b:"),d):
            raise ValueError("invalid source accepted")
    checks={}
    for name,before,after in [
        ("boundary","if t>255","if t>=255"),
        ("saturation","t=255\n   c=0","t=255"),
        ("reset","if f[i].tag&128","if False"),
        ("narrow","u64(a[i].value)*u64(f[i].weight)","u64(a[i].value*f[i].weight)"),
        ("mutation","a[i].value=u8(t)","a[i].value=u8(t)\n  f[i].weight=1"),
        ("position","u64(f[i].weight)","(i%5+1)"),
        ("carry","c=t%128","c=0")]:
        if src.count(before)!=1:
            raise ValueError(name)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            err=build("plain",src.replace(before,after),d)
            if err: raise ValueError(err)
            checks[name]=judge(d,2,"hidden")
            if not checks[name] or not judge(d,2,"speed"):
                raise ValueError(("missed",name))
    return checks


if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd in ("open","edit"):live(cmd,sys.argv[2])
    elif cmd=="prepare":prepare(Path(sys.argv[2]))
    elif cmd=="collect":print(json.dumps(collect(Path(sys.argv[2])),indent=2,ensure_ascii=False))
    elif cmd=="replay":print(json.dumps(replay(json.loads(Path(sys.argv[2]).read_text())),indent=2))
    elif cmd=="freeze":print(json.dumps(freeze(),indent=2))
    else: raise ValueError(cmd)
