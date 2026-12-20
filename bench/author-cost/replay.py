"""Replay trusted 2.0.0 submissions from the repository root."""
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0,str(root/"bench/peers"))
from compare import tokens

def out(*cmd):
    return sp.check_output(cmd,text=True).strip()

def run(*cmd):
    sp.run(cmd,check=True)

def samples(xs):
    mid=median(xs)
    return dict(median=mid,mad=median(abs(x-mid) for x in xs),samples=xs)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

feedback=json.loads((here/"feedback.json").read_text())
guide=root/"skills/rillasm/NATIVE.md"
task=(here/"task.txt").read_text().rstrip()
text={}
for name,comment in feedback.items():
    source=(here/name).read_text()
    ra=name.endswith(".ra")
    language="RillASM 2.0.0" if ra else "Rust 2021"
    text[name+"/prompt"]="Language: "+language+"\n"+task+("\n"+guide.read_text().rstrip() if ra else "")
    text[name+"/source"]=source
    text[name+"/reply"]=source+"END\n"+comment
rill=root/"rill"
report=dict(rill=out(rill,"--version"),rust=out("rustc","-Vv"),gcc=out("gcc","-dumpfullversion"),
            python=platform.python_version(),cpu=next(s for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
            affinity=sorted(os.sched_getaffinity(0)),tokens=tokens(text),hashes={p.name:digest(p) for p in (here/"task.txt",here/"plan.txt",here/"check.c",guide)},results={})
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    run("gcc","-O2","-c",here/"check.c","-o","check.o")
    for mistake in ("p[i]>k","(uint32_t)(d*d)"):
        bad="""#include <stdint.h>
uint64_t toll(uint16_t *p, int32_t n, uint16_t k){
 uint64_t s=0;
 for(int i=0;i<n;++i) if(p[i]>=k){uint64_t d=p[i]-k+1;s+=d*d;}
 return s;
}"""
        bad=bad.replace("p[i]>=k",mistake) if ">" in mistake else bad.replace("d*d",mistake)
        Path("bad.c").write_text(bad)
        run("gcc","-O2","bad.c","check.o","-o","bad")
        if sp.run(["./bad"]).returncode!=1:
            raise SystemExit("missed control "+mistake)
    for model in ("astra","sol"):
        pair=[model+".ra",model+".rs"]
        builds={name:[] for name in pair}
        times={name:[] for name in pair}
        for i in range(7):
            for name in pair[::1 if i%2 else -1]:
                obj=Path(name+".o")
                obj.unlink(missing_ok=True)
                cmd=([rill,"app",here/name,"--emit","obj","--target","x86-64"] if name.endswith(".ra")
                     else ["rustc","--edition=2021","-O","-C","panic=abort","-C","target-cpu=x86-64","--crate-type=lib","--emit=obj",here/name])
                start=perf_counter_ns()
                run(*cmd,"-o",obj)
                elapsed=(perf_counter_ns()-start)/1e6
                if i: builds[name].append(elapsed)
                run("gcc","check.o",obj,"-o",name+".exe")
                out("./"+name+".exe")
        for i in range(12):
            for name in pair[::1 if i%2 else -1]:
                times[name].append(int(out("./"+name+".exe"))/1e6)
        for name in pair:
            obj=Path(name+".o")
            report["results"][name]=dict(build_ms=samples(builds[name]),batch_ms=samples(times[name]),
                                       object_bytes=obj.stat().st_size,sha256=digest(obj))
print(json.dumps(report,indent=2))
