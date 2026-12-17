"""Fresh CLI development and a maintenance edit. Trusted authors only."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import time
from tasks import BRIEFS,RULES,reference,mutant,cases

HERE=Path(__file__).resolve().parent
MODES=("base","short","rust","go")
RILL=MODES[:2]
ASSIGN={f"{i}{j}":mode for i in "123" for j,mode in zip("abcd",MODES)}
LIMIT=3


def digest(b):
    return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()


def package(mode):
    return Path(os.environ["PKG" if mode=="base" else "SHORT"]).resolve()


def packet(mode):
    title=dict(base="RillASM",short="RillASM",go="Go",rust="Rust 2021")[mode]+"\n"
    if mode in RILL:
        title+=(package(mode)/"skills/rillasm/SKILL.md").read_text()
    return title+RULES


def lookup(mode,arg):
    if mode in RILL:
        refs=package(mode)/"skills/rillasm/references"
        names=sorted(p.name for p in refs.iterdir() if p.is_file())
        arg=arg.removeprefix("references/")
        if arg in names:
            return (refs/arg).read_text()
        extra=" ".join(names)+"\n"
        if mode=="base":
            return extra
        p=sp.run([package(mode)/"rill","ref"]+([arg] if arg else []),capture_output=True,text=True,timeout=10)
        return (p.stderr if p.returncode else p.stdout)+("" if arg else extra)
    peer={
      "rust":{"io":'use std::io::{Read,Write};fn main(){let mut b=vec![];std::io::stdin().read_to_end(&mut b).unwrap();std::io::stdout().write_all(&b).unwrap()}',
              "bytes":"for x in b.chunks_exact(2){let v=u16::from_le_bytes([x[0],x[1]]);}",
              "loops":"for &x in &b{} for i in 0..b.len(){}","types":"u8 u16 u32 u64 usize. x as u64"},
      "go":{"io":'package main\nimport("io";"os")\nfunc main(){b,_:=io.ReadAll(os.Stdin);os.Stdout.Write(b)}',
            "bytes":'binary.LittleEndian.Uint16(b[i:]) from "encoding/binary"',
            "loops":"for i,x:=range b{}","types":"byte uint16 uint32 uint64 int. uint64(x)"}
    }[mode]
    return "\n".join(peer.get(s," ".join(peer)) for s in arg.split(","))+"\n"


def build(mode,src,d,arm=False):
    exe=d/"app"
    exe.unlink(missing_ok=True)
    name="main."+dict(go="go",rust="rs").get(mode,"rill")
    (d/name).write_text(src)
    if mode=="rust":
        cmd=["rustc","--edition=2021","-O","-C","linker-features=-lld",
             "--error-format=short","--color=never",name,"-o","app"]
    elif mode=="go":
        cmd=["go","build","-o","app",name]
    else:
        cmd=[package(mode)/"rill","build",name,"--target","aarch64" if arm else "x86-64","-o","app"]
        if mode=="short":
            cmd.append("-q")
    p=sp.run(cmd,cwd=d,capture_output=True,text=True,timeout=60)
    if not p.returncode:
        if not exe.is_file():
            raise ValueError("no executable")
        return ""
    lines=p.stderr.splitlines()
    msg=next((line for line in lines if name+":" in line and "warning:" not in line),p.stderr or "compile failed")
    if mode=="base":
        msg=p.stderr
    return msg.strip().replace(str(d),"TRIAL")[:320]


def judge(d,i,group,arm=False):
    cmd=([shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if arm else [])+[d/"app"]
    for j,(data,want) in enumerate(cases(i,group)):
        try:
            p=sp.run(cmd,cwd=d,input=data,capture_output=True,timeout=10)
        except sp.TimeoutExpired:
            return f"{group} {j} timeout"
        if p.returncode or p.stdout!=want or p.stderr:
            msg=f"{group} {j} exit {p.returncode}"
            if group=="public":
                msg+=f" in {data!r} want {want!r} got {p.stdout[:32]!r} stderr {p.stderr[:32]!r}"
            return msg
    return ""


def patch(src,raw):
    if not raw.lstrip().startswith("["):
        return raw,True
    try:
        pairs=json.loads(raw)
        if not isinstance(pairs,list) or not pairs:
            raise ValueError()
        new=src
        for pair in pairs:
            if not isinstance(pair,list) or len(pair)!=2 or not all(isinstance(s,str) for s in pair):
                raise ValueError()
            old,value=pair
            if not old or new.find(old)<0 or new.find(old)!=new.rfind(old):
                raise ValueError()
            new=new.replace(old,value,1)
        new.encode()
        return new,True
    except (ValueError,RecursionError):
        return src,False


def event(mode,prior,cmd,arg="",raw=""):
    if not prior:
        if cmd!="open":
            raise ValueError(cmd)
        return dict(cmd="./open",packet=packet(mode),brief=BRIEFS[0]+"\n",stage=1)
    stage=prior[-1]["stage"]
    if stage>len(BRIEFS) or cmd=="open":
        raise ValueError(cmd)
    if cmd=="ref":
        return dict(cmd=("./ref "+arg).strip(),feedback=lookup(mode,arg),stage=stage)
    if cmd!="put":
        raise ValueError(cmd)
    drafts=[e for e in prior if e["cmd"]=="./put"]
    last=drafts[-1]["source"] if drafts else ""
    src,valid=patch(last,raw)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        msg=build(mode,src,d) if valid else "Invalid patch. Previous source retained."
        msg=msg or judge(d,stage,"public")
    advance=not msg or sum(e["task"]==stage for e in drafts)+1>=LIMIT
    i=stage+int(advance)
    return dict(cmd="./put",payload=raw,source=src,valid=valid,task=stage,public=not msg,stage=i,
        feedback=(msg or "ok")+"\n",brief=("" if not advance else
        (BRIEFS[i-1]+"\n" if i<=len(BRIEFS) else "done\n")))


def prepare(root):
    names=("PATH","LD_LIBRARY_PATH","GOAMD64","GOPROXY","GOTELEMETRY","GOTOOLCHAIN","GOCACHE","PKG","SHORT")
    env="".join(f"export {k}={shlex.quote(os.environ[k])}\n" for k in names if k in os.environ)
    for key in ASSIGN:
        folder=root/key
        folder.mkdir(parents=True)
        for cmd in ("open","put","ref"):
            f=folder/cmd
            f.write_text("#!/bin/sh\n"+env+"exec python3 -B "+shlex.quote(str(HERE/"study.py"))+f' {cmd} {key} "$@"\n')
            f.chmod(0o700)


def live(cmd,key,*args):
    import fcntl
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


def score(mode,i,src):
    report={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for arm in ([False,True] if mode in RILL else [False]):
            name="aarch64" if arm else "x86-64"
            error=build(mode,src,d,arm)
            report[name]=dict(error=error) if error else {k:judge(d,i,k,arm) for k in ("public","hidden","speed")}
    return report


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
    if patch("aaa",'[["aa","a"]]')!=("aaa",False):
        raise ValueError("overlap")
    data={"instructions":digest((HERE/"instructions.txt").read_bytes()),"fixtures":{},"packets":{},
          "references":{},"mutants":{},"assembly":{}}
    for i,brief in enumerate(BRIEFS,1):
        data["fixtures"][i]=dict(brief=brief,**{k:[[digest(x),digest(y)] for x,y in cases(i,k)]
                                              for k in ("public","hidden","speed")})
        for mode in MODES:
            data["packets"][mode]=digest(packet(mode))
            src=reference(mode,i)
            res=score(mode,i,src)
            if any(any(r.values()) for r in res.values()):
                raise ValueError((mode,i,res))
            data["references"][mode+str(i)]=digest(src)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"main.rill").write_text(reference("base",i))
            for target in ("x86-64","aarch64"):
                asm=[sp.check_output([package(m)/"rill","asm","main.rill","--target",target],cwd=d) for m in RILL]
                if asm[0]!=asm[1]:
                    raise ValueError("assembly changed")
                data["assembly"][target+"/"+str(i)]=digest(asm[0])
        probe=score("short",i,mutant(i))
        if not all(r.get("hidden") for r in probe.values()):
            raise ValueError(probe)
        data["mutants"][i]=probe
    return data


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    if cmd=="prepare":
        prepare(Path(args[0]))
    elif cmd in ("open","ref","put"):
        live(cmd,*args)
    else:
        result=freeze() if cmd=="freeze" else collect(Path(args[0])) if cmd=="collect" else replay(json.loads(Path(args[0]).read_bytes()))
        print(json.dumps(result,indent=2))
