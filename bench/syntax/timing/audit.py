"""Offline inspection after recruitment. Run at the checkout root on Linux AVX2."""
import ast
import json
import os
from pathlib import Path
import platform
import random
from statistics import median
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from kernels import A,B,build,decode_safe,digest,line,parse
from native import ROUTES,execute
from trial import order


def read(name):
    return json.loads((HERE.parent/(name+".json")).read_bytes())


def classes(phase,rows):
    """Undo just the task rotation, retaining each participant's chosen operations."""
    seen={}
    groups={}
    reference=[line("ordinary",row) for row in rows]
    def add(lines,slot):
        source="\n".join(lines)+"\n"
        funcs=parse(source)
        tree=tuple(ast.dump(f.tree) for f in funcs.values())
        if tree not in seen:
            key=phase+str(len(seen))
            seen[tree]=key
            emitted=execute(phase,tuple(range(7)),source)
            if any(route["passed"]!="1111111" for route in emitted["routes"].values()):
                raise ValueError(slot)
            groups[key]=dict(source=source,slots=[],**emitted)
        g=groups[seen[tree]]
        if slot:
            g["slots"].append(slot)
        if g["header"]!=controls["header"]:
            raise ValueError(slot)
        # Re-emit every draft in the same function order, even when trees match.
        for tag,(target,backend) in ROUTES.items():
            asm=build.assemble(funcs,backend,target,4)[0]
            if digest(asm)!=g["routes"][tag]["asm"] or digest(build.header(funcs))!=g["header"]:
                raise ValueError((slot,tag))
    controls=read("freeze")["controls"][phase]
    add(reference,None)
    if groups[phase+"0"]["routes"]!=controls["routes"]:
        raise ValueError(phase)
    for slot,author in read(phase).items():
        for event in author["events"]:
            lines=[""]*7
            for i,text in zip(order(author["block"]),event["payload"].strip().splitlines(),strict=True):
                lines[i]=decode_safe(author["mode"],rows[i],text)[0]
            add(lines,slot)
    return groups


def caller(rows):
    calls=[]
    for name,args,store,*_ in rows:
        params=(["o"] if store else [])+[dict(u="x",v="y").get(a,a) for a in args]+["N"]
        calls.append(("" if store else "s+=")+"rill_"+name+"("+",".join(params)+");")
    return """#include "api.h"
#include <stdio.h>
#include <time.h>
enum { N=4096, R=512 };
static uint32_t x[N],y[N],o[N];
static uint64_t now(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC_RAW,&t);
    return 1000000000ull*t.tv_sec+t.tv_nsec;
}
int main(void){
    for (unsigned i=0;i<N;i++){x[i]=(i+11)*2654435761u;y[i]=(i+7)*1664525u+1013904223u;}
    for(unsigned pass=0;pass<2;pass++){
        uint32_t s=0;
        uint64_t a=now();
        for(unsigned j=0;j<R;j++){
            uint32_t k=(j+1)*22695477u;
            """+"\n            ".join(calls)+"""
        }
        uint64_t b=now();
        for (unsigned j=0;j<16*R;j++){"""+calls[0]+"""}
        uint64_t c=now();
        if(pass) printf("%lu %lu %u\\n",b-a,c-b,s+o[73]);
    }
}
"""


def summarize(xs):
    m=median(xs)
    return dict(median=m,mad=median(abs(x-m) for x in xs),samples=xs.copy())


def run(groups,d):
    jobs={}
    paths={}
    for key,g in groups.items():
        (d/"api.h").write_text(build.header(parse(g["source"])))
        (d/"call.c").write_text(caller(A if key[0]=="A" else B))
        for tag in ("x86","direct"):
            target,backend=ROUTES[tag]
            asm=build.assemble(parse(g["source"]),backend,target,4)[0]
            h=digest(asm)
            if h!=g["routes"][tag]["asm"]:
                raise ValueError(key)
            if h not in jobs:
                path=d/(key+"-"+tag)
                (d/"kernel.s").write_text(asm)
                sp.run(["gcc","-O2",d/"call.c",d/"kernel.s","-o",path],check=True)
                paths[h]=path
                jobs[h]=dict(variant=key,route=tag,linked_bytes=path.stat().st_size,
                             build_ms=[],batch_ns_per_lane=[],skew_ns_per_lane=[])
            g["routes"][tag]["timed_as"]=paths[h].name
    checks={}
    report={}
    for seed in (5641,8723):
        rng=random.Random(seed)
        keys=list(jobs)
        for _ in range(11):
            rng.shuffle(keys)
            for h in keys:
                job=jobs[h]
                key=job["variant"]
                target,backend=ROUTES[job["route"]]
                start=perf_counter_ns()
                asm=build.assemble(parse(groups[key]["source"]),backend,target,4)[0]
                elapsed=perf_counter_ns()-start
                if digest(asm)!=h:
                    raise ValueError(key)
                batch,skew,checksum=map(int,sp.check_output([paths[h]]).split())
                if checksum!=checks.setdefault(key[0],checksum):
                    raise ValueError(key)
                job["build_ms"].append(elapsed/1e6)
                job["batch_ns_per_lane"].append(batch/(4096*512*7))
                job["skew_ns_per_lane"].append(skew/(4096*512*16))
        report[seed]={paths[h].name:{k:summarize(v) if isinstance(v,list) else v for k,v in j.items()}
                      for h,j in jobs.items()}
        for j in jobs.values():
            for v in j.values():
                if isinstance(v,list):
                    v.clear()
    return dict(checksums=checks,series=report)


if __name__=="__main__":
    cpu=int(sys.argv[1]) if len(sys.argv)>1 else min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    model=next(s.split(":")[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name"))
    groups={**classes("A",A),**classes("B",B)}
    with tempfile.TemporaryDirectory() as tmp:
        report=run(groups,Path(tmp))
    print(json.dumps(dict(cpu=cpu,model=model,python=platform.python_version(),
                          gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                          groups=groups,**report),indent=2))
