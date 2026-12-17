"""Matched fresh and repeated builds. Only run with reviewed, verified drafts."""
import json
from pathlib import Path
import random
from statistics import median
import subprocess as sp
import sys
import tempfile
import time

from study import HERE,ASSIGN,MODES,control,build,judge,cases,digest
from metrics import metrics
sys.path.insert(0,str(HERE.parent))
from portfolio import setup,run_case,text_bytes


def measure(rows,scores,d):
    summary=metrics(rows,scores)
    passed={k:[next(e["source"] for e in reversed(rows[k]["edits"]) if e["stage"]==s) for s in (1,2)]
            for k,outcome in summary["outcome"].items() if outcome["passed"]}
    report=setup()
    del report["results"]
    report.update(rust=sp.check_output(["rustc","-V"],text=True).strip(),
                  go=sp.check_output(["go","version"],text=True).strip(),
                  sources={k:list(map(digest,v)) for k,v in passed.items()})
    if not passed:
        return report
    order=list(passed)
    rng=random.Random(93801)
    samples={k:{m:[] for m in ("diagnose","repair","edit","repeat","clean")} for k in order}
    commands={}
    # Precompute public inputs before the first round. Exclude execution from build timing.
    for stage in (1,2):
        cases(stage,"public")
    for turn in range(6):
        rng.shuffle(order)
        for k in order:
            m=ASSIGN[k]
            first,second=passed[k]
            wd=d/f"{turn}-{k}"
            wd.mkdir()
            # Unique comment per chain and clean build avoids reusing Go's main object
            # from an earlier round. The repeat uses the same comment and same file.
            suffix=digest(str(wd))[:16]
            for label,stage,src in (("diagnose",0,control(m,0)),("repair",1,first),
                                    ("edit",2,second),("repeat",2,second),("clean",2,second)):
                if label=="clean":
                    wd=d/f"new-{turn}-{k}"
                    wd.mkdir()
                    suffix=digest(str(wd))[:16]
                start=time.perf_counter_ns()
                err=build(m,src,wd,nonce=suffix)
                ms=(time.perf_counter_ns()-start)/1e6
                if bool(err)!=(stage==0):
                    raise ValueError((label,k,err))
                if stage and judge(wd,stage,"public"):
                    raise ValueError((label,k))
                if turn:samples[k][label].append(ms)
            commands[k]=[wd/"app"]
        print("round",turn,file=sys.stderr,flush=True)
    data,want=cases(2,"speed")[0]
    runtime=run_case(d,"stage2",data,commands,rounds=11)
    if runtime["output"]!=digest(want):
        raise ValueError("speed oracle")
    report.update(runtime=runtime,rss_kib={})
    sp.run(["gcc","-O2",HERE.parent/"jpeg/rss.c","-o",d/"rss"],check=True)
    for k,(cmd,) in commands.items():
        report["linked_text"][k]=text_bytes(cmd)
        rss=[]
        for _ in range(3):
            p=sp.run([d/"rss",cmd],input=data,capture_output=True,check=True,timeout=30)
            if p.stdout!=want:raise ValueError("rss oracle")
            rss.append(int(p.stderr))
        report["rss_kib"][k]=rss
    def stats(x):
        mid=median(x)
        return dict(median=mid,mad=median(abs(t-mid) for t in x),samples=x)
    report["build_ms"]={k:{n:stats(x) for n,x in v.items()} for k,v in samples.items()}
    report["by_mode"]={}
    for m in MODES:
        ids=[k for k in passed if ASSIGN[k]==m]
        if ids:
            row={n:median(median(samples[k][n]) for k in ids) for n in samples[ids[0]]}
            row.update(runtime=median(runtime["median_ms"][k] for k in ids),
                       rss_kib=median(median(report["rss_kib"][k]) for k in ids),
                       text=median(report["linked_text"][k] for k in ids))
            report["by_mode"][m]=row
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(*(json.loads(Path(p).read_text()) for p in sys.argv[1:]),Path(tmp)),indent=2))
