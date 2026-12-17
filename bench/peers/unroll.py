"""Exploratory GCC loop unrolling on the same baseline x86-64 library and caller."""
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns
from compare import HERE, control, digest, setup, stats


def measure(d):
    info=setup()
    rill=control(d)
    source=d/"demos/kernels.rk"
    sp.run([rill,"header",source,"-o",d/"api.h"],check=True)
    c=sp.check_output([rill,"c",source])
    caller=HERE/"arrays/bench.c"
    info.update(c=digest(c),caller=digest(caller.read_bytes()),text_bytes={},assembly={})
    flags=["gcc","-O3","-std=c11","-ffp-contract=off","-fno-asynchronous-unwind-tables",
           "-march=x86-64","-S","-x","c","-","-o","-"]
    # Restrict the hint to the unsigned min map and leave the other loops alone.
    clip=c.index(b"void rill_clip(")
    hinted=c[:clip]+c[clip:].replace(b"    for (",b"    #pragma GCC unroll 4\n    for (",1)
    if hinted==c:
        raise ValueError("missing clip loop")
    variants={"base":[],"unroll":["-funroll-loops"]}
    if "--hint" in sys.argv:
        info["hinted_c"]=digest(hinted)
        variants["clip4"]=[]
    specialized=c[:clip]+b'__attribute__((optimize("unroll-loops")))\n'+c[clip:]
    if "--function" in sys.argv:
        info["specialized_c"]=digest(specialized)
        variants["function"]=[]
    inputs={"clip4":hinted,"function":specialized}
    rng=random.Random(9213)
    keys=list(variants)
    builds={k:[] for k in keys}
    rows={}
    for i in range(10):
        rng.shuffle(keys)
        for key in keys:
            start=perf_counter_ns()
            asm=sp.check_output(flags+variants[key],input=inputs.get(key,c))
            elapsed=perf_counter_ns()-start
            if i:
                builds[key].append(elapsed/1e6)
            if not i:
                if key=="base" and asm!=sp.check_output([rill,"asm",source,"--target","x86-64"]):
                    raise ValueError("unmatched control")
                info["assembly"][key]=digest(asm)
                obj=d/(key+".o")
                sp.run(["as","-o",obj,"-"],input=asm,check=True)
                info["text_bytes"][key]=int(sp.check_output(["size",obj]).splitlines()[1].split()[0])
                sp.run(["gcc","-O2","-I",d,caller,obj,"-o",d/key],check=True)
    for i in range(3):
        rng.shuffle(keys)
        for key in keys:
            lines=sp.check_output([d/key],text=True).splitlines()
            if len(lines)!=14:
                raise ValueError(key)
            for row in lines:
                n,reps,dot,clip,gain=map(int,row.split())
                for name,t in zip(("dot","clip","gain"),(dot,clip,gain)):
                    rows.setdefault(f"{name}-{n}",{}).setdefault(key,[]).append(t/reps)
    info["gcc_ms"]={k:stats(v) for k,v in builds.items()}
    info["ns_per_call"]={k:{v:stats(xs) for v,xs in r.items()} for k,r in rows.items()}
    return info


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve()),indent=2))
