"""Pair identical historical author code across compilers to investigate pilot regressions."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from statistics import median
import random
import time
from portfolio import run_case, setup, sha
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/"ten"))
from study import compile_app,repo,cases,OLD

def run():
    report=setup()
    answers=json.loads((base/"ten/answers.json").read_text())
    old=[r for r in answers if r["mode"]=="old"]
    rng=random.Random(274)
    report["compiler"]=sp.check_output(["git","rev-parse","HEAD"],cwd=repo,text=True).strip()
    report["method"]+=". All three 0.2.1 drafts per task, identical input to both compilers. Warmup then five shuffled builds, 11 executions."
    for i in OLD:
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (data,out),=cases(i,"speed")
            programs={r["id"]+m:(m,r["tasks"][str(i)][-1]["source"]) for r in old for m in ("old","plain")}
            samples={k:[] for k in programs}
            keys=list(programs)
            commands={}
            for turn in range(6):
                rng.shuffle(keys)
                for k in keys:
                    folder=d/(k+str(turn))
                    folder.mkdir()
                    m,src=programs[k]
                    start=time.perf_counter_ns()
                    exe=compile_app(m,i,src,folder)
                    ms=(time.perf_counter_ns()-start)/1e6
                    if turn: samples[k].append(ms)
                    if sp.check_output([exe],input=data)!=out: raise ValueError((k,i))
                    commands[k]=[exe]
            result=run_case(d,str(i),data,commands,11)
            if result["output"]!=sha(out): raise ValueError(i)
            result["build_ms"]=samples
            result["median_build_ms"]={k:median(v) for k,v in samples.items()}
            result["source"]={k:sha(s.encode()) for k,(_,s) in programs.items()}
            result["text"]={}
            for k,(exe,) in commands.items():
                sp.run(["objcopy","--dump-section",".text=text.bin",exe],cwd=d,check=True)
                result["text"][k]=sha((d/"text.bin").read_bytes())
            print(i,[(metric,round(median(result[metric][k] for k in keys if k.endswith("plain"))/
                   median(result[metric][k] for k in keys if k.endswith("old")),3))
                   for metric in ("median_build_ms","median_ms")],
                   [result["text"][r["id"]+"plain"]==result["text"][r["id"]+"old"] for r in old],
                   file=sys.stderr,flush=True)
            report["results"].append(result)
    return report

if __name__=="__main__":
    print(json.dumps(run(),indent=2))
