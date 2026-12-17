"""Isolate the 128 threshold loop, excluding driver and filesystem."""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
from measure import HERE, ROOT, DEMO, digest, stats


BASE="369e6467e8e686cbbe11260b775117c7ca5ac2e0"


def measure(d):
    archive=sp.check_output(["git","archive",BASE,"rill","compiler"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    original=sp.check_output([d/"rill","asm",DEMO],text=True)
    greater=original.replace("pcmpeqb xmm0, xmm2\n    pand xmm0, xmm4","pminub xmm0, xmm4")
    greater=greater.replace("setbe dl","seta dl").replace("    sub rsi, rax\n    mov rax, rsi\n","")
    bits=greater.replace("psubusb xmm0, xmm3\n    pminub xmm0, xmm4","psrlw xmm0, 7\n    pand xmm0, xmm4")
    bits=bits.replace("cmp edx, 127\n    seta dl","shr edx, 7")
    bits=bits[:bits.index("    mov eax,")]+bits[bits.index("    mov eax, 0x01010101"):]
    if bits!=sp.check_output([ROOT/"rill","asm",DEMO],text=True):
        raise ValueError("checkout differs from the shifted loop")
    variants={"compare":original,"minimum":greater,"shifted":bits}
    if len(set(variants.values()))!=3:
        raise ValueError("unrecognized input assembly")
    files=[]
    for name,asm in variants.items():
        path=d/(name+".s")
        path.write_text(asm.replace("rill_main",name))
        files.append(path)
    sp.run(["gcc","-O2",HERE/"loop.c",*files,"-o",d/"run"],check=True)
    rows={}
    for line in sp.check_output([d/"run"],text=True).splitlines():
        n,j,reps,ns=map(int,line.split())
        rows.setdefault(n,{}).setdefault(list(variants)[j],[]).append(ns/reps)
    return dict(affinity=sorted(os.sched_getaffinity(0)),
                assembly={k:digest(v.encode()) for k,v in variants.items()},
                ns_per_call={n:{k:stats(xs) for k,xs in r.items()} for n,r in rows.items()})


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve()),indent=2))
