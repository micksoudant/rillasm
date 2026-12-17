"""Steady-state kernels at baseline and AVX2. Separate native callers avoid cgo."""
import json
import os
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from compare import setup,control,stats,digest


def run(d):
    info=setup()
    rill=control(d)
    source=d/"demos/kernels.rk"
    sp.run([rill,"header",source,"-o",d/"api.h"],check=True)
    info["files"]={f.name:digest(f.read_bytes()) for f in [source,*sorted(HERE.glob("*"))] if f.is_file() and f.suffix!=".json"}
    variants=[]
    for arch,level in (("x86-64","v1"),("avx2","v3")):
        asm=d/(arch+".s")
        sp.run([rill,"asm",source,"--target",arch,"-o",asm],check=True)
        obj=d/(arch+".o")
        sp.run(["rustc","-O","-C","panic=abort","-C","target-cpu=x86-64"+("-v3" if level=="v3" else ""),
                "--crate-type=lib","--emit=obj",HERE/"kernels.rs","-o",obj],check=True)
        for tag,kernel in (("rill",asm),("rust",obj)):
            exe=d/(tag+"-"+level)
            sp.run(["gcc","-O2","-I",d,HERE/"bench.c",kernel,"-o",exe],check=True)
            variants.append(exe)
        exe=d/("go-"+level)
        sp.run(["go","build","-o",exe,HERE/"bench.go",HERE/"kernels.go"],env=dict(os.environ,GOAMD64=level),check=True)
        variants.append(exe)
    rows={}
    rng=random.Random(137)
    for i in range(3):
        rng.shuffle(variants)
        for path in variants:
            lines=sp.check_output([path],text=True).splitlines()
            if len(lines)!=14:
                raise ValueError(path.name)
            for row in lines:
                n,reps,*ns=map(int,row.split())
                if n not in (4096,1048579) or reps!=2**24//n or len(ns)!=3:
                    raise ValueError(row)
                for key,t in zip(("dot","clip","gain"),ns):
                    rows.setdefault(f"{key}-{n}",{}).setdefault(path.name,[]).append(t/reps)
    info["ns_per_call"]={k:{v:stats(xs) for v,xs in sorted(r.items())} for k,r in rows.items()}
    return info


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
