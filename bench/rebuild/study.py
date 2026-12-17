"""Log all packet reads, drafts, edits, builds and public feedback. No hidden feedback."""
from pathlib import Path
import json
import shlex
import subprocess as sp
import sys
import tempfile
import time
from verify import HERE,public,score
from oracle import sha

NAMES=("one","two")
LIMIT=8

def dump(obj):
    print(json.dumps(obj,indent=2,ensure_ascii=False))

def freeze(package):
    files=sorted(p for p in package.rglob("*") if p.is_file())
    core=["brief.txt","instructions.txt","oracle.py","oracle.json","raster.py","screen.py",
          "controls.py","controls.json","study.py","verify.py","metrics.py","../sky/states.py",
          "../../apps/skylark.rill"]
    return dict(revision="eb2777f",authors=NAMES,limit=LIMIT,
                package={str(p.relative_to(package)):sha(p.read_bytes()) for p in files},
                protocol={k:sha((HERE/k).read_bytes()) for k in core},
                tools={k:sp.check_output(v,text=True).splitlines()[0] for k,v in {
                    "python":["python3","-V"],"gcc":["gcc","-dumpfullversion"],
                    "sdl":["pkg-config","--modversion","sdl3"],
                    "arm":["aarch64-linux-gnu-gcc","-dumpfullversion"],
                    "qemu":["qemu-aarch64-static","--version"]}.items()})

def prepare(package,root):
    if json.loads(json.dumps(freeze(package)))!=json.loads((HERE/"freeze.json").read_text()):
        raise ValueError("manifest mismatch")
    for name in NAMES:
        d=root/name
        d.mkdir(parents=True)
        for action in ("open","ref","submit","edit","show"):
            p=d/action
            p.write_text("#!/bin/sh\nexec "+shlex.join(["python3","-B",str(HERE/"study.py"),str(package),action])+' "$@"\n')
            p.chmod(0o700)

def read(package,cmd):
    skill=package/"skills/rillasm"
    if cmd=="open": return (HERE/"brief.txt").read_text()+"\n"+(skill/"SKILL.md").read_text()
    if cmd in ("ref apps","ref contract","ref language"):
        return (skill/"references"/(cmd.split()[1]+".md")).read_text()
    raise ValueError("unknown read")

def source(old,cmd,payload):
    if cmd=="submit": return payload
    if cmd!="edit": raise ValueError("expected edit")
    for a,b in json.loads(payload):
        if not a or old.count(a)!=1: raise ValueError("edit needs a unique match")
        old=old.replace(a,b)
    return old

def live(package,cmd):
    path=Path("attempts.jsonl")
    if cmd=="open":
        path.touch(exist_ok=False)
        history=[]
    else:
        history=[json.loads(line) for line in path.read_text().splitlines()]
    attempts=[r for r in history if r["cmd"] in ("submit","edit")]
    previous=attempts[-1]["source"] if attempts else ""
    if len(attempts)>=LIMIT or (attempts and attempts[-1]["public"]): raise ValueError("finished")
    event=dict(cmd=cmd)
    if cmd in ("submit","edit"):
        event["payload"]=sys.stdin.read()
        try:
            src=source(previous,cmd,event["payload"])
        except (TypeError,ValueError):
            event.update(source=previous,compiled=False,public=False,answer="invalid edit, previous source retained\n")
        else:
            with tempfile.TemporaryDirectory() as tmp:
                result=public(src,package,Path(tmp))
            event.update(source=src,answer=result.pop("feedback")+"\n",**result)
    else:
        event["answer"]=previous if cmd=="show" else read(package,cmd)
    now=time.monotonic_ns()
    if history:
        event["elapsed_ms"]=(now-history[0]["start"])/1e6
    else:
        event["start"]=now
    with path.open("a") as f: f.write(json.dumps(event,ensure_ascii=False)+"\n")
    print(event["answer"],end="",flush=True)

def collect(root):
    rows={}
    for name in NAMES:
        entries=[json.loads(line) for line in (root/name/"attempts.jsonl").read_text().splitlines()]
        del entries[0]["start"]
        rows[name]=entries
    return rows

def replay(package,rows):
    if set(rows)!=set(NAMES): raise ValueError("author count")
    result={}
    for key,events in rows.items():
        previous=""
        trials=[]
        if [r["cmd"] for r in events].count("open")!=1 or events[0]["cmd"]!="open":
            raise ValueError("missing or duplicate packet")
        for event in events:
            cmd=event["cmd"]
            if trials and trials[-1]["public"]: raise ValueError("late action")
            if cmd not in ("submit","edit"):
                if event["answer"]!=(previous if cmd=="show" else read(package,cmd)): raise ValueError(cmd)
                continue
            try:
                src=source(previous,cmd,event["payload"])
            except (TypeError,ValueError):
                src=previous
                check=dict(compiled=False,public=False,feedback="invalid edit, previous source retained",passed=False)
            else:
                check=score(src,package)
            if src!=event["source"] or check["feedback"]+"\n"!=event["answer"] or any(
                    check[k]!=event[k] for k in ("compiled","public")):
                raise ValueError((key,cmd,"public replay differs",check["feedback"]))
            check["source"]=sha(src.encode())
            trials.append(check)
            previous=src
            print(key,len(trials),check["passed"],file=sys.stderr,flush=True)
        if len(trials)>LIMIT: raise ValueError("budget")
        result[key]=trials
    return result

if __name__=="__main__":
    package=Path(sys.argv[1]).resolve()
    cmd=sys.argv[2]
    if cmd=="freeze": dump(freeze(package))
    elif cmd=="prepare": prepare(package,Path(sys.argv[3]))
    elif cmd=="collect": dump(collect(Path(sys.argv[3])))
    elif cmd=="replay": dump(replay(package,json.loads(Path(sys.argv[3]).read_text())))
    else: live(package," ".join(sys.argv[2:]))
