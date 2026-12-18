"""Re-use the peer callers. Change only clip for the paired SSE2 vs GCC test."""
import json
import os
from pathlib import Path
import random
import statistics
import subprocess as sp
import tempfile

root=Path(__file__).resolve().parents[2]
src=root/"bench/peers/arrays"
rill=root/"rill"


def run(*args,**kwargs):
    return sp.check_output(args,cwd=out,text=True,**kwargs)


with tempfile.TemporaryDirectory() as temp:
    out=Path(temp)
    lines=(root/"demos/kernels.rk").read_text().splitlines()
    for name,pick in (("clip",True),("other",False)):
        (out/(name+".rk")).write_text("\n".join(l for l in lines if l.startswith("clip ")==pick))
    run(rill,"header",root/"demos/kernels.rk","-o","api.h")
    run(rill,"obj","other.rk","--target","x86-64","-o","other.o")
    size={}
    for name,options in (("gcc",["--backend","gcc"]),("direct",["--backend","direct"])):
        run(rill,"obj","clip.rk","--target","x86-64",*options,"-o",name+".o")
        size[name]=int(run("size",name+".o").splitlines()[1].split()[0])
        run("gcc","-O2","-I.",src/"bench.c","other.o",name+".o","-o",name)
    run("rustc","-O","-C","panic=abort","-C","target-cpu=x86-64",
        "--crate-type=lib","--emit=obj",src/"kernels.rs","-o","rust.o")
    run("gcc","-O2","-I.",src/"bench.c","rust.o","-o","rust")
    run("go","build","-o","go",src/"bench.go",src/"kernels.go",env=dict(os.environ,GOAMD64="v1"))
    jobs=["direct","rust","go","gcc"]
    rows={n:{name:[] for name in jobs} for n in (4096,1048579)}
    rng=random.Random(137)
    for i in range(5):
        rng.shuffle(jobs)
        for tag in jobs:
            batch=run(out/tag).splitlines()
            if len(batch)!=14:
                raise ValueError(tag)
            for item in batch:
                n,reps,_,ns,_=map(int,item.split())
                if reps!=2**24//n:
                    raise ValueError(item)
                rows[n][tag].append(round(ns/reps,3))
    print(json.dumps(dict(text_bytes=size,ns_per_call=rows),indent=2))
