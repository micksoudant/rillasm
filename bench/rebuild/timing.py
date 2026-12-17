"""Measure the untouched original and correct final submissions from the frozen package."""
import json
from pathlib import Path
import random
import statistics as st
import subprocess as sp
import sys
import tempfile
import time

from verify import HERE,EXPECTED
from study import freeze
sys.path.insert(0,str(HERE.parent))
from portfolio import setup,sha,text_bytes

def launch(argv,d):
    t=time.perf_counter_ns()
    output=sp.check_output(argv,cwd=d,timeout=30)
    return (time.perf_counter_ns()-t)/1e6,output

def measure(package,answers,results,d):
    if json.loads(json.dumps(freeze(package)))!=json.loads((HERE/"freeze.json").read_text()):
        raise ValueError("package drift")
    info=setup()
    del info["results"]
    info["method"]="Single core, shuffled rounds, fresh output per build and fresh processes. First round excluded."
    src=dict(original=(HERE.parents[1]/"apps/skylark.rill").read_text())
    for name,drafts in results.items():
        if drafts and drafts[-1]["passed"]:
            src[name]=answers[name][-1]["source"]
            if sha(src[name].encode())!=drafts[-1]["source"]: raise ValueError(name)
    info["sources"]={k:sha(s.encode()) for k,s in src.items()}
    for k,s in src.items(): (d/(k+".rill")).write_text(s)
    order=list(src)
    rng=random.Random(632)
    samples={k:{m:[] for m in ("build_ms","snapshot_ms","wall_ms","mean_ns","p50_ns","p95_ns","p99_ns",
                                "rss_kib")} for k in order}
    binary={}
    app={}
    for i in range(8):
        rng.shuffle(order)
        for k in order:
            exe=d/(k+str(i))
            ms,_=launch([package/"rill","build",k+".rill","--target","x86-64","-o",exe],d)
            h=sha(exe.read_bytes())
            if binary.setdefault(k,h)!=h: raise ValueError((k,"unstable build"))
            if sha(launch([exe,"--snapshot"],d)[1])!=EXPECTED["snapshot"]: raise ValueError(k)
            if i: samples[k]["build_ms"].append(ms)
            app[k]=exe
    info["elf"]=binary
    sp.run(["gcc","-O2",HERE.parent/"jpeg/rss.c","-o",d/"rss"],check=True)
    for k,exe in app.items():
        info["linked_text"][k]=text_bytes(exe)
        for i in range(3):
            run=sp.run([d/"rss",exe,"--bench"],capture_output=True,check=True,timeout=30)
            samples[k]["rss_kib"].append(int(run.stderr))
    for i in range(16):
        rng.shuffle(order)
        for k in order:
            snapshot,data=launch([app[k],"--snapshot"],d)
            if sha(data)!=EXPECTED["snapshot"]: raise ValueError("snapshot drift")
            ms,output=launch([app[k],"--bench"],d)
            times=sorted(map(int,output.split()))
            if len(times)!=1200 or times[0]<=0: raise ValueError("bad samples")
            if i:
                for name,val in dict(snapshot_ms=snapshot,wall_ms=ms,p50_ns=st.median(times),
                                     p95_ns=times[1139],p99_ns=times[1187],mean_ns=st.mean(times)).items():
                    samples[k][name].append(val)
    def summary(v):
        m=st.median(v)
        return dict(median=m,mad=st.median(abs(x-m) for x in v),samples=v)
    info["timing"]={k:{m:summary(v) for m,v in metrics.items()} for k,metrics in samples.items()}
    return info

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report=measure(Path(sys.argv[1]).resolve(),*(json.loads(Path(p).read_text()) for p in sys.argv[2:]),Path(tmp))
        print(json.dumps(report,indent=2))
