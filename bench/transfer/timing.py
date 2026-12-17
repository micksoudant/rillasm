"""Measure verified submissions and fixed-source controls separately."""
import json
from pathlib import Path
import random
from statistics import median
import subprocess as sp
import sys
import tempfile
import time

from study import HERE,ASSIGN,MODES,RILL,BRIEFS,reference,build,judge,cases,digest
from metrics import metrics
sys.path.insert(0,str(HERE.parent))
from portfolio import setup,run_case,text_bytes


def measure(rows,scores,d,*,ASSIGN=ASSIGN,RILL=RILL,MODES=MODES,BRIEFS=BRIEFS,
            reference=reference,build=build,cases=cases,judge=judge,metrics=metrics):
    summary=metrics(rows,scores)
    report=setup()
    report.update(rust=sp.check_output(["rustc","-V"],text=True).strip(),
                  go=sp.check_output(["go","version"],text=True).strip())
    sp.run(["gcc","-O2",HERE.parent/"jpeg/rss.c","-o",d/"rss"],check=True)
    rng=random.Random(93801)
    modes={**ASSIGN,**{"control-"+m:m for m in ("base","short")}}
    for i in range(1,len(BRIEFS)+1):
        passed={k:next(e["source"] for e in reversed(rows[k]) if e.get("task")==i)
                for k,r in summary["outcome"].items() if r["last"][i-1]}
        passed.update({"control-"+m:reference(m,i) for m in ("base","short")})
        order=list(passed)
        samples={k:[] for k in order}
        commands={}
        cases(i,"public")
        for turn in range(6):
            rng.shuffle(order)
            for k in order:
                mode=modes[k]
                wd=d/f"{i}-{turn}-{k}"
                wd.mkdir()
                code=passed[k]+"\n"+("#" if mode in RILL else "//")+digest(str(wd))[:16]+"\n"
                start=time.perf_counter_ns()
                err=build(mode,code,wd)
                ms=(time.perf_counter_ns()-start)/1e6
                if err or judge(wd,i,"public"):
                    raise ValueError((k,i,err))
                if turn:
                    samples[k].append(ms)
                commands[k]=[wd/"app"]
        data,want=cases(i,"speed")[0]
        runtime=run_case(d,str(i),data,commands,rounds=11)
        if runtime["output"]!=digest(want):
            raise ValueError("speed oracle")
        rss={}
        for k,(cmd,) in commands.items():
            report["linked_text"][f"{i}/{k}"]=text_bytes(cmd)
            rss[k]=[]
            for _ in range(3):
                p=sp.run([d/"rss",cmd],input=data,capture_output=True,check=True,timeout=30)
                if p.stdout!=want:
                    raise ValueError("rss oracle")
                rss[k].append(int(p.stderr))
        groups={}
        for mode in (*MODES,"control-base","control-short"):
            keys=[k for k in passed if (ASSIGN.get(k,k)==mode)]
            if keys:
                groups[mode]=dict(build_ms=median(median(samples[k]) for k in keys),
                      runtime_ms=median(runtime["median_ms"][k] for k in keys),
                      rss_kib=median(median(rss[k]) for k in keys),
                      text=median(report["linked_text"][f"{i}/{k}"] for k in keys))
        report["results"].append(dict(task=i,sources={k:digest(v) for k,v in passed.items()},
                runtime=runtime,rss_kib=rss,build_ms=samples,groups=groups))
        print("task",i,file=sys.stderr,flush=True)
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(*(json.loads(Path(p).read_bytes()) for p in sys.argv[1:]),Path(tmp)),indent=2))
