"""Generate isolated input directories. Score after all six authors lock."""
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from cards import CARDS,EDITS
from submit import compile_source,Error

MODES=["plain","ascii","han","han","plain","ascii"]
def inputs():
    rng=random.Random(93811)
    yield from [b"",b"\x00",b"\xff",bytes(range(256)),bytes(range(255,-1,-1)),b"\xff"*100001,
                b"\x00\xff"*65537,b"\x01"*4095+b"\xff\xff\x00\xff",b"\xff"*262146+b"\x00"]
    for n in [2,3,7,63,64,65,255,256,257,4095,4096,4097,65535,65536,65537,131071,131072,131073]:
        yield rng.randbytes(n)
        yield bytes(rng.choices([0,1,128,254,255,255,255],k=n))

def oracle(task,data):
    if task=="A": n=sum(i*v for i,v in enumerate(data,1))%(1<<64)
    if task=="B": n=sum(b>a for a,b in zip(data,data[1:]))
    if task=="C": n=sum(v==255 and (i==0 or data[i-1]!=255) for i,v in enumerate(data))
    return f"{n}\n".encode()

def sha(b):
    return hashlib.sha256(b).hexdigest()

def packet(i):
    mode=MODES[i]
    files={"card.md":CARDS[mode].encode(),"edit.src":EDITS[mode].encode(),"mode":mode.encode(),
           "brief.md":(HERE/"brief.md").read_bytes(),"submit.py":(HERE/"submit.py").read_bytes(),
           "agent/dense.py":(ROOT/"agent/dense.py").read_bytes()}
    for p in (ROOT/"skills/rillasm/scripts").iterdir():
        if p.is_file(): files[str(p.relative_to(ROOT))]=p.read_bytes()
    return files

def freeze():
    return dict(order=["ABC"]*3+["CBA"]*3,modes=MODES,
        files=[{k:sha(v) for k,v in packet(i).items()} for i in range(6)],
        protocol=sha(Path(__file__).read_bytes()), scoring=sha((HERE/"score.cjs").read_bytes()),
        inputs=[sha(data) for data in inputs()])

def prepare(d):
    locked=freeze()
    for i in range(6):
        folder=d/str(i)
        folder.mkdir(parents=True)
        for k,b in packet(i).items():
            f=folder/k
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(b)
    print(json.dumps(locked,indent=2))

def score(d):
    assert json.loads((HERE/"freeze.json").read_text())==freeze()
    tests=list(inputs())
    outputs={task:[oracle(task,v) for v in tests] for task in "ABC"}
    results=[]
    for i,mode in enumerate(MODES):
        folder=d/str(i)
        assert all((folder/k).read_bytes()==v for k,v in packet(i).items())
        entry=dict(mode=mode,brief=(folder/"brief.md").read_text(),card=CARDS[mode],edit=EDITS[mode],tasks={})
        for task in "ABC":
            rows=json.loads((folder/(task+".json")).read_text())
            assert 1<=len(rows)<=2 and rows[-1]["source"]==(folder/(task+".src")).read_text()
            for row in rows:
                row.update(built=False,passed=0,total=len(tests),failures=[])
                try:
                    src=compile_source(mode,row["source"])
                except (Error,ValueError,SyntaxError,RecursionError): continue
                with tempfile.TemporaryDirectory() as t:
                    exe=Path(t)/"test"
                    p=sp.run([ROOT/"rill","build","-","-o",exe],input=src.encode(),capture_output=True)
                    if p.returncode: continue
                    row["built"]=True
                    row["asm"]=sha(sp.check_output([ROOT/"rill","asm","-"],input=src.encode()))
                    for j,data in enumerate(tests):
                        try:
                            p=sp.run([exe],input=data,capture_output=True,timeout=2)
                            ok=p.returncode==0 and p.stdout==outputs[task][j]
                        except sp.TimeoutExpired: ok=False
                        if ok: row["passed"]+=1
                        else: row["failures"].append(j)
            entry["tasks"][task]=rows
        results.append(entry)
    print(json.dumps(results,ensure_ascii=False,indent=2))

if __name__=="__main__":
    {"prepare":prepare,"score":score}[sys.argv[1]](Path(sys.argv[2]))
