"""Freeze isolated packets. Evaluate one draft per author against an independent byte oracle."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
from cards import cards,modes,starter

here=Path(__file__).resolve().parent
repo=here.parents[1]
sys.path.insert(0,str(repo))
from agent.dense import unpack
import build

def inputs():
    yield from (b"",b"\x00",b"\xff",bytes(range(256)),bytes(range(255,-1,-1))*256,
                b"\x10\x01\x10",b"a"*254+b"b"*255+b"c"*256,b"\x99"*100003)
    rand=random.Random(479)
    for n in (15,16,17,255,256,257,4095,4096,4097,65535,65536,65537,130003):
        yield rand.randbytes(n)
        yield bytes(rand.choices([0,7,9,16,17,254,255],k=n))

def expected(data):
    counts=Counter(data)
    return b"P5\n16 16\n255\n"+bytes(max(0,255-counts[x*16+y]) for y in range(16) for x in range(16))

def sha(b):
    return hashlib.sha256(b).hexdigest()

def packet(m):
    return {"card.txt":cards[m],"brief.txt":(here/"brief.txt").read_text(),"view.src":starter[m]}

def freeze():
    return dict(packets=[{k:sha(s.encode()) for k,s in packet(m).items()} for m in modes],
                inputs=[sha(s) for s in inputs()],files={str(p.relative_to(repo)):sha(p.read_bytes()) for p in
                    [here/"study.py",here/"cards.py",here/"count.cjs",repo/"agent/dense.py",
                     *sorted(p for p in (repo/"skills/rillasm/scripts").iterdir() if p.is_file())]})

def compile_app(row,d,arm=False):
    mode=row["mode"]
    exe=d/"app"
    suffix={"rust":"rs","go":"go"}.get(mode,"rill")
    for f in ("main","view"):
        source=row[f]
        if mode in ("ascii","han"): source=unpack(source,mode)
        (d/(f+"."+suffix)).write_text(source)
    if mode=="rust":
        cmd=["rustc","--edition=2021","-O","-C","linker-features=-lld","main.rs","-o",exe]
    elif mode=="go":
        cmd=["go","build","-o",exe,"main.go","view.go"]
    else:
        cmd=[repo/"rill","build","main.rill","--target","aarch64" if arm else "x86-64","-o",exe]
    p=sp.run(cmd,cwd=d,capture_output=True,timeout=60)
    if p.returncode:
        raise ValueError(p.stderr.decode().replace(str(d),"PACKET")[:500])
    return exe

def check(row,arm):
    result=dict(passed=0,failures=[])
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        try:
            exe=compile_app(row,d,arm)
        except (ValueError,SyntaxError) as e:
            result["error"]=str(e)
            return result
        if row["mode"] not in ("rust","go"):
            target="aarch64" if arm else "x86-64"
            result["assembly"]=sha(sp.check_output([repo/"rill","asm","main.rill","--target",target],cwd=d))
        for i,data in enumerate(inputs()):
            try:
                p=sp.run([*(build.runner("aarch64") if arm else []),exe],input=data,capture_output=True,timeout=3,cwd=d)
                if p.returncode==0 and p.stdout==expected(data):
                    result["passed"]+=1
                    continue
            except sp.TimeoutExpired:
                pass
            result["failures"].append(i)
    return result

if __name__=="__main__":
    action=sys.argv[1]
    if action=="prepare":
        for i,m in enumerate(modes):
            d=Path(sys.argv[2])/str(i)
            d.mkdir(parents=True)
            for k,s in packet(m).items(): (d/k).write_text(s)
        print(json.dumps(freeze(),indent=2))
    else:
        if freeze()!=json.loads((here/"freeze.json").read_text()): raise ValueError("protocol drift")
        saved=json.loads((here/"answers.json").read_text()) if action=="replay" else None
        rows=[]
        for i,m in enumerate(modes):
            d=None if saved else Path(sys.argv[2])/str(i)
            row={"mode":m,**{f:saved[i][f] if saved else (d/(f+".src")).read_text() for f in ("main","view")}}
            row["host"]=check(row,False)
            if m not in ("rust","go"): row["arm"]=check(row,True)
            rows.append(row)
        if saved and saved!=rows: raise ValueError("results changed")
        print(json.dumps(rows,ensure_ascii=False,indent=2))
