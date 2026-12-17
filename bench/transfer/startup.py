"""Matched CLI latency with a private checked-hash compilation cache in a disposable copy."""
from pathlib import Path
import random
import json
from statistics import median
import shutil
import subprocess as sp
import tempfile
import time
import sys
from study import HERE,package,digest,reference,cases
sys.path.insert(0,str(HERE.parent))
from portfolio import setup

def measure(d):
    report=setup()
    report["method"]="Four programs rotated, one warm-up per program then interleaved checks and builds"
    report["python"]=sp.check_output(["python3","-V"],text=True).strip()
    roots={}
    for m in ("base","short","warm"):
        root=roots[m]=d/m
        root.mkdir()
        src=package("short" if m=="warm" else m)
        shutil.copy2(src/"rill",root/"rill")
        shutil.copytree(src/"skills",root/"skills",ignore=shutil.ignore_patterns("__pycache__"))
    start=time.perf_counter_ns()
    sp.run(["python3","-E","-S","-m","compileall","--invalidation-mode","checked-hash","-q",
            "skills/rillasm/scripts"],cwd=roots["warm"],check=True)
    report["prepare_ms"]=(time.perf_counter_ns()-start)/1e6
    rng=random.Random(3017)
    for i in range(1,5):
        src=reference("short",i)
        (d/"main.rill").write_text(src)
        data,want=cases(i,"speed")[0]
        row=dict(task=i,source=digest(src),output=digest(want))
        for action in ("check","build"):
            samples={k:[] for k in roots}
            keys=list(roots)
            for turn in range(9):
                rng.shuffle(keys)
                for k in keys:
                    exe=d/"app"
                    exe.unlink(missing_ok=True)
                    cmd=[roots[k]/"rill",action,"main.rill"]+([] if k=="base" else ["-q"])
                    if action=="build":
                        cmd+=["-o","app"]
                    start=time.perf_counter_ns()
                    sp.run(cmd,cwd=d,capture_output=True,check=True)
                    ms=(time.perf_counter_ns()-start)/1e6
                    if turn:
                        samples[k].append(ms)
                    if action=="build":
                        h=digest(exe.read_bytes())
                        if row.setdefault("binary",h)!=h or sp.check_output([exe],input=data)!=want:
                            raise ValueError((k,i))
            row[action]=samples
        report["results"].append(row)
    for action in ("check","build"):
        def values(k):
            return [x for row in report["results"] for x in row[action][k]]
        report[action]=dict(median_ms={k:median(values(k)) for k in roots},
           paired_change={k:median(x/y-1 for x,y in zip(values(k),values("short"))) for k in ("base","warm")})
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp)),indent=2))
