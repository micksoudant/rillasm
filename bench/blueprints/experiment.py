"""Fresh repairs against one checked accumulator. Trusted local authors only."""
import fcntl
import functools
import json
import os
from pathlib import Path
import random
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
sys.path.insert(0,str(HERE.parent/"transfer"))
import study
import metrics
import timing
from study import digest,package,patch
from agent.blueprint import expand,Error

FOLLOWUP=len(sys.argv)>1 and sys.argv[1]=="--followup"
MODES=("base","short","rust","go","method")
ASSIGN={f"{i}{j}":m for i in "123" for j,m in zip("abcde",MODES)}
if FOLLOWUP:
    MODES=("short","method")
    ASSIGN={k:m for k,m in ASSIGN.items() if m in MODES}
RILL=("base","short","method")
BRIEFS=[
    "Fix. Sum 3*x+5*y+7*z over consecutive stdin byte triples (x,y,z). Ignore incomplete tail.",
    "Change. Now zero-pad an incomplete tail to three bytes and cap each triple's contribution at 255 before summing."
]
RULES="Small fast CLI. Keep Stats and add signature. Call add per triple. Standard library only. Binary stdin up to 8 MiB. Print decimal sum plus LF only. Three tries per stage. Bad builds keep edits. Invalid patches keep source.\n"


@functools.lru_cache(None)
def reference(mode,i):
    ext={"rust":"rs","go":"go","method":"bp"}.get(mode,"rill")
    src=(HERE/("score."+ext)).read_text()
    if i==0:
        return src.replace(",b[j+2]","").replace(",p[2]","").replace(",b[2]","")
    if i==1:
        return src
    if mode=="rust":
        return src.replace("self.n+=3","self.n+=(3").replace("y as u64+7*z as u64","y as u64+7*z as u64).min(255)").replace("let mut s=","while b.len()%3!=0{b.push(0)}let mut s=")
    if mode=="go":
        return src.replace("s.n+=3","s.n+=min(255,3").replace("7*uint64(z)","7*uint64(z))").replace("s:=Stats","for len(b)%3!=0{b=append(b,0)};s:=Stats")
    indent="  " if mode=="method" else " "
    src=src.replace(":a[0].n+=",":\n"+indent+"v=").replace("7*u64(z)","7*u64(z)\n"+indent+"a[0].n+=255 if v>255 else v")
    return src.replace("b=slurp();","r=slurp();b=buffer(len(r)+2);copy(b,0,r,0,len(r));")


def engine(mode):
    return "short" if mode=="method" else mode


def build(mode,src,d,arm=False):
    if mode=="method":
        try:
            src=expand(src)
        except Error as e:
            return f"main.bp:{e.info['line']}:{e.info['column']} {e.info['code']} {e}"[:320]
        except (ValueError,SyntaxError,RecursionError) as e:
            return str(e)[:320] or "Expansion failed."
    return study.build(engine(mode),src,d,arm)


@functools.lru_cache(None)
def cases(i,group):
    r=random.Random(87801)
    if group=="public":
        inputs=[b"",bytes([1,2,3,4,0,9,2]),bytes([255,0,1,1,2])]
    elif group=="hidden":
        inputs=[bytes(x) for x in ([1],[0,2],[0,1,0],[0,0,1],[84,0,0],[85,0,0],[86,0,0],
                                   [1,1,1,2,3,4],[255,255,255,255,255],[0,1,0,1,0,0,0,0,1])]
        inputs+=[r.randbytes(n) for n in (3,7,30,31,32,63,64,65,4095,4096,4097,65536,65537)]
        block=b"\xff"*(8*1024*1024)
        boundary=(len(block)//3*15*255 if i==1 else (len(block)+2)//3*255)
    else:
        inputs=[r.randbytes(2097151)]
    def oracle(b):
        if i==1:
            n=len(b)//3*3
            return 3*sum(b[:n:3])+5*sum(b[1:n:3])+7*sum(b[2:n:3])
        b+=bytes(-len(b)%3)
        return sum(min(255,3*x+5*y+7*z) for x,y,z in zip(b[::3],b[1::3],b[2::3]))
    results=[(b,f"{oracle(b)}\n".encode()) for b in inputs]
    if group=="hidden":
        results.append((block,f"{boundary}\n".encode()))
    return results


def judge(d,i,group,arm=False):
    cmd=([shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if arm else [])+[d/"app"]
    for j,(b,want) in enumerate(cases(i,group)):
        try:
            p=sp.run(cmd,cwd=d,input=b,timeout=10,capture_output=True)
        except sp.TimeoutExpired:
            return f"{group} {j} timeout"
        if p.returncode or p.stdout!=want or p.stderr:
            details=f" {b!r} want {want!r} got {p.stdout[:32]!r}" if group=="public" else ""
            return f"{group} {j} exit {p.returncode}"+details
    return ""


def score(mode,i,src):
    report={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for arm in ([False,True] if mode in RILL else [False]):
            err=build(mode,src,d,arm)
            report["aarch64" if arm else "x86-64"]=dict(error=err) if err else {
                g:judge(d,i,g,arm) for g in ("public","hidden","speed")}
    return report


def opening(mode):
    if mode in ("short","method"):
        guide=study.lookup("short","repair")
        if mode=="method":
            guide+="s.f(x) calls f(s,x) on a record span.\n"
    else:
        guide=study.packet(mode).removesuffix(study.RULES)
    src=reference(mode,0)
    with tempfile.TemporaryDirectory() as tmp:
        diag=build(mode,src,Path(tmp))
        if not diag:
            raise ValueError(mode)
    return dict(cmd="./open",packet=guide+RULES+src,feedback=diag+"\n",brief=BRIEFS[0]+"\n",stage=1)


def event(mode,prior,cmd,arg="",raw=""):
    if not prior:
        if cmd!="open":
            raise ValueError(cmd)
        return opening(mode)
    stage=prior[-1]["stage"]
    if stage>2 or cmd=="open":
        raise ValueError(cmd)
    if cmd=="ref":
        return dict(cmd=("./ref "+arg).strip(),feedback=study.lookup(engine(mode),arg),stage=stage)
    if cmd!="put":
        raise ValueError(cmd)
    drafts=[e for e in prior if e["cmd"]=="./put"]
    last=drafts[-1]["source"] if drafts else reference(mode,0)
    src,valid=patch(last,raw)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        msg=build(mode,src,d) if valid else "Invalid patch. Previous source retained."
        msg=msg or judge(d,stage,"public")
    advance=not msg or sum(e["task"]==stage for e in drafts)+1>=3
    i=stage+int(advance)
    return dict(cmd="./put",payload=raw,source=src,valid=valid,task=stage,public=not msg,stage=i,
        feedback=(msg or "ok")+"\n",brief=("" if not advance else
        (BRIEFS[i-1]+"\n" if i<=2 else "done\n")))


def prepare(root):
    names=("TMPDIR","PATH","LD_LIBRARY_PATH","GOAMD64","GOPROXY","GOTELEMETRY","GOTOOLCHAIN","GOCACHE","PKG","SHORT")
    env="".join(f"export {k}={shlex.quote(os.environ[k])}\n" for k in names if k in os.environ)
    option=" --followup" if FOLLOWUP else ""
    for key in ASSIGN:
        folder=root/key
        folder.mkdir(parents=True)
        for cmd in ("open","put","ref"):
            f=folder/cmd
            f.write_text("#!/bin/sh\n"+env+"exec python3 -B "+shlex.quote(str(HERE/"experiment.py"))+f'{option} {cmd} {key} "$@"\n')
            f.chmod(0o700)


def live(cmd,key,*args):
    with Path(".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return locked(cmd,key,*(a.strip() for a in args))


def locked(cmd,key,*args):
    if Path.cwd().name!=key or len(args)>int(cmd=="ref"):
        raise ValueError(key)
    log=Path("attempts.jsonl")
    prior=[] if cmd=="open" else list(map(json.loads,log.read_text().splitlines()))
    start=prior[0]["start"] if prior else time.monotonic_ns()
    e=event(ASSIGN[key],prior,cmd,*args,raw=sys.stdin.read() if cmd=="put" else "")
    e["elapsed_ms"]=(time.monotonic_ns()-start)/1e6
    if not prior:
        e["start"]=start
    with log.open("a" if prior else "x") as f:
        print(json.dumps(e),file=f)
    print("".join(e.get(k,"") for k in ("packet","feedback","brief")),end="")


def collect(root):
    rows={}
    for key in ASSIGN:
        events=list(map(json.loads,(root/key/"attempts.jsonl").read_text().splitlines()))
        events[0].pop("start")
        rows[key]=events
    return rows


def replay(rows):
    if rows.keys()!=ASSIGN.keys():
        raise ValueError("assignments")
    results={}
    for key,mode in ASSIGN.items():
        scores=results[key]=[]
        prior=[]
        for saved in rows[key]:
            cmd,*args=saved["cmd"][2:].split(" ",1)
            e=event(mode,prior,cmd,*args,raw=saved.get("payload",""))
            if {**e,"elapsed_ms":saved["elapsed_ms"]}!=saved:
                raise ValueError((key,cmd,len(prior)))
            prior.append(e)
            if cmd=="put":
                res=score(mode,e["task"],e["source"]) if e["valid"] else {}
                ok=bool(res) and all(not any(r.values()) for r in res.values())
                scores.append(dict(task=e["task"],source=digest(e["source"]),results=res,passed=ok))
    return results


def freeze():
    data=dict(instructions=digest((HERE/"instructions.txt").read_bytes()),starters={},fixtures={},
              references={},mutants={},assembly={},lookup={})
    for mode in MODES:
        e=opening(mode)
        data["starters"][mode]=e
        data["lookup"][mode]=digest(study.lookup(engine(mode),""))
    for i,brief in enumerate(BRIEFS,1):
        data["fixtures"][i]=dict(brief=brief,**{k:[[digest(x),digest(y)] for x,y in cases(i,k)]
                                              for k in ("public","hidden","speed")})
        for m in MODES:
            src=reference(m,i)
            res=score(m,i,src)
            if any(any(r.values()) for r in res.values()):
                raise ValueError((m,i,res))
            data["references"][m+str(i)]=digest(src)
        for target in ("x86-64","aarch64"):
            asm=[sp.check_output([package(engine(m))/"rill","asm","-","--target",target],
                  input=(expand(reference(m,i)) if m=="method" else reference(m,i)).encode()) for m in RILL]
            if len(set(asm))!=1:
                raise ValueError((target,i))
            data["assembly"][target+"/"+str(i)]=digest(asm[0])
    for key,i,src in (("order",1,reference("short",1).replace("b[j+2],b[j+1]","b[j+1],b[j+2]")),
                      ("tail",2,reference("short",2).replace("len(r)+2","len(r)")),
                      ("cap",2,reference("short",2).replace("255 if v>255 else v","v")),
                      ("old",2,reference("short",1))):
        result=score("short",i,src)
        if not all(r.get("hidden") for r in result.values()):
            raise ValueError((key,result))
        data["mutants"][key]=result
    return data


def costs(rows,scores):
    # Retain the interruption and its entire extra author-facing instruction.
    paused=json.loads((HERE/"interruption.json").read_bytes())
    match="1d" in rows and digest(json.dumps(rows["1d"],sort_keys=True))==paused["row_sha256"]
    extras={"1d":[paused["message"]]} if match else None
    return metrics.metrics(rows,scores,extras=extras,ASSIGN=ASSIGN,MODES=MODES,HERE=HERE,BRIEFS=BRIEFS)


if __name__=="__main__":
    cmd,*args=sys.argv[2 if FOLLOWUP else 1:]
    if cmd=="prepare":
        prepare(Path(args[0]))
    elif cmd in ("open","ref","put"):
        live(cmd,*args)
    else:
        if cmd=="freeze":
            result=freeze()
        elif cmd=="collect":
            result=collect(Path(args[0]))
        elif cmd=="replay":
            result=replay(json.loads(Path(args[0]).read_bytes()))
        else:
            rows,scores=(json.loads(Path(p).read_bytes()) for p in args)
            if cmd=="metrics":
                result=costs(rows,scores)
            elif cmd=="timing":
                with tempfile.TemporaryDirectory() as tmp:
                    result=timing.measure(rows,scores,Path(tmp),ASSIGN=ASSIGN,RILL=RILL,MODES=MODES,
                        BRIEFS=BRIEFS,reference=reference,build=build,cases=cases,judge=judge,metrics=costs)
            else:
                raise ValueError(cmd)
        print(json.dumps(result,indent=2))
