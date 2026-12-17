"""Measure game trace and control lengths on the native u32 AVX2 backend."""
import json
from itertools import permutations
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"peers"))
from compare import digest, stats, tokens

REV="863b330d346f355ec26bf73790126e4b23b0fdcc"
SOURCE=ROOT/"demos/berth/tides.rk"
TRACE=ROOT/"demos/berth/trace.json"
OPT=ROOT/"compiler/avx.py"
FILES=(SOURCE,TRACE,OPT,HERE/"caller.c",Path(__file__).resolve(),HERE.parent/"peers/compare.py")
ARMS=("alpha","flags","new")


def array(xs):
    return "{"+",".join(str(x)+"u" for x in xs)+"}"


def trace(d):
    rows={"sail":[],"damage":[]}
    for r in json.loads(TRACE.read_text()):
        fn,a,b,mask,out=(r[key] for key in ("fn","a","b","mask","out"))
        if len(a)!=(3 if fn=="sail" else 2) or len(a)!=len(b):
            raise ValueError(r)
        if not all(type(v)==int and 0<=v<=0xffffffff for v in [*a,*b,mask]):
            raise ValueError(r)
        expected=[((x-bool(y&mask))&0xffffffff if fn=="sail" else max(0,x-y)) for x,y in zip(a,b)]
        if out!=expected:
            raise ValueError(r)
        rows[fn].append("{"+f"{array(a)},{array(b)},{mask}u,{array(out)}"+"}")
    if not all(rows.values()):
        raise ValueError("Both kernels must be exercised")
    (d/"trace.h").write_text("".join(
        "static const struct sample "+label+"[]={\n"+",\n".join(rows[fn])+"};\n"
        for label,fn in (("travel","sail"),("hits","damage"))))
    return {k:len(v) for k,v in rows.items()}


def assemble(d):
    archive=sp.check_output(["git","archive",REV,"rill","compiler"],cwd=ROOT)
    code={}
    for name in ARMS:
        p=d/name
        p.mkdir()
        sp.run(["tar","-xf","-","-C",p],input=archive,check=True)
        if name!="alpha":
            text=OPT.read_text()
            if name=="flags":
                # Isolate the two arithmetic rewrites without short map handling.
                key="short = fn.output and"
                if text.count(key)!=1:
                    raise ValueError("short path selector changed")
                text=text.replace(key,"short = False and")
            (p/"compiler/avx.py").write_text(text)
        flags=["asm",SOURCE,"--backend","direct","--target","avx2"]
        asm=sp.check_output([p/"rill",*flags])
        if name=="new" and asm!=sp.check_output([ROOT/"rill",*flags]):
            raise ValueError("checkout assembly changed")
        obj=d/(name+".o")
        sp.run(["as","--64","-o",obj,"-"],input=asm.replace(b"rill_",name.encode()+b"_"),check=True)
        nm=sp.check_output(["nm","-S","--defined-only",obj],text=True).splitlines()
        sizes={line.split()[-1].removeprefix(name+"_"):int(line.split()[1],16)
               for line in nm if " T " in line}
        if set(sizes)!={"sail","damage"}:
            raise ValueError(sizes)
        code[name]=dict(assembly=digest(asm),body_bytes=sizes)
    return code


def run(d):
    report=dict(control=REV,sources={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in FILES},
        python=platform.python_version(),affinity=sorted(os.sched_getaffinity(0)),
        cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                 if s.startswith("model name")),
        gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
        tokens=tokens({"tides":SOURCE.read_text()}),trace=trace(d),code=assemble(d),ns={})
    for i,order in enumerate(permutations(ARMS)):
        trial=",".join(order)
        sp.run(["gcc","-O2","-I",d,HERE/"caller.c",*(d/(name+".o") for name in order),
                "-o",d/"run"],check=True)
        rows={"sail":{},"damage":{}}
        cmd=[d/"run"]+([] if i%2==0 else ["reverse"])
        for line in sp.check_output(cmd,text=True).splitlines():
            route,n,index,reps,ns=map(int,line.split())
            fn=("damage","sail")[route]
            rows[fn].setdefault(str(n) if n else "trace",{}).setdefault(ARMS[index],[]).append(ns/reps)
        report["ns"][trial]={fn:{n:{k:stats(samples[1:]) for k,samples in arms.items()}
                                for n,arms in cases.items()} for fn,cases in rows.items()}
    elapsed={name:[] for name in ARMS}
    for i in range(10):
        for j in range(3):
            name=ARMS[(i+j)%3]
            cmd=[d/name/"rill","asm",SOURCE,"--backend","direct","--target","avx2"]
            start=perf_counter_ns()
            asm=sp.check_output(cmd)
            ns=perf_counter_ns()-start
            if digest(asm)!=report["code"][name]["assembly"]:
                raise ValueError("nondeterministic output")
            if i:
                elapsed[name].append(ns/1e6)
    report["emit_ms"]={k:stats(v) for k,v in elapsed.items()}
    return report


if __name__=="__main__":
    if platform.machine()!="x86_64" or "avx2" not in Path("/proc/cpuinfo").read_text().split():
        raise SystemExit("Requires Linux x86-64 AVX2")
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
