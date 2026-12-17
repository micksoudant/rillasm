"""Recompute saved hashes, statistics, source lengths and input answers."""
import json
from pathlib import Path
import random
import subprocess as sp
import tempfile

from measure import BASE, HERE, ROOT, DEMO, compilers, digest, stats, variants
from compare import tokens


def verify_rows(rows,keys,count):
    if set(rows)!=set(keys):
        raise ValueError("unexpected programs")
    for k,row in rows.items():
        xs=row["samples"]
        if len(xs)!=count or min(xs)<=0 or stats(xs)!=row:
            raise ValueError((k,count))


def report(name,files):
    info=json.loads((HERE/(name+".json")).read_text())
    if info["baseline"]!=BASE or info["sources"]!={p.name:digest(p.read_bytes()) for p in files}:
        raise ValueError(f"{name} compiler or source mismatch")
    return info


def verify(d):
    drivers=compilers(d)
    common=[DEMO,HERE/"measure.py",drivers["direct"].parent/"compiler/sum_x86.py"]
    arms={k:sp.check_output([exe,"asm",DEMO],text=True) for k,exe in drivers.items()}
    if arms["direct"]!=sp.check_output([ROOT/"rill","asm",DEMO],text=True):
        raise ValueError("checkout assembly changed")
    arms.update(variants(arms["direct"]))
    sizes={}
    for k,asm in arms.items():
        obj=d/(k+".o")
        sp.run(["as","--64","-o",obj,"-"],input=asm,text=True,check=True)
        sizes[k]=int(sp.check_output(["size",obj]).splitlines()[1].split()[0])
    hashes={k:digest(asm.encode()) for k,asm in arms.items()}
    if len(set(hashes.values()))!=len(arms):
        raise ValueError("duplicate assembly")
    sources=dict(baseline=DEMO,direct=DEMO,rust=HERE/"energy.rs",
                 rust_sse2=HERE/"sse2.rs",go=HERE/"energy.go",go_unroll=HERE/"unroll.go")
    counts=tokens({k:p.read_text() for k,p in sources.items()})
    payload=random.Random(67).randbytes(64*1024**2+37)
    inputs={}
    for n in (0,65536,8*1024**2+37,len(payload)):
        data=payload[:n]
        inputs[str(n)]=(digest(data),f"{sum(x*x for x in data)%(1<<64)}\n")
    for suffix,seed in (("",6101),("-repeat",6102)):
        loop=report("loops"+suffix,common+[HERE/"caller.c"])
        if loop["assembly"]!=hashes or loop["text_bytes"]!=sizes:
            raise ValueError("assembly or size changed")
        if list(map(int,loop["ns_per_call"]))!=[0,1,3,4,7,8,15,16,31,32,63,64,257,4096,65536,8388645]:
            raise ValueError("unexpected kernel sizes")
        for rows in loop["ns_per_call"].values():
            verify_rows(rows,arms,3*len(arms))
        stream=report("streams"+suffix,common+[*sources.values(),HERE/"streams.py",
                                             HERE.parent/"peers/compare.py"])
        if stream["order_seed"]!=seed or stream["tokens"]!=counts:
            raise ValueError("seed or token count changed")
        verify_rows(stream["build_ms"],sources,9)
        if stream["run_ms"].keys()!=inputs.keys():
            raise ValueError("unexpected stream sizes")
        for n,run in stream["run_ms"].items():
            if inputs[n]!=(run["input"],run["expected"]):
                raise ValueError(f"input or answer changed at {n} bytes")
            verify_rows(run["timings"],sources,15)
        print(seed,"sources, assembly, text sizes, inputs, answers, tokens and statistics verified")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp).resolve())
