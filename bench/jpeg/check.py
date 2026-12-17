"""Pixel oracle and truncation checks for the shipped decoder on two Linux targets."""
from itertools import product
import json
from pathlib import Path
import random
import shutil
import subprocess as sp
import tempfile
from profile import jpeg, ref, repo
from run import cases


def corpus():
    dims=[(1,1),(3,7),(8,8),(9,9),(16,28),(127,99),(640,257)]
    quality=(1,2,7,10,30,50,75,90,98,100)
    flags=[[],["-optimize"],["-sample","2x2"],["-qslots","1"]]
    for i,((w,h),q,args,pattern) in enumerate(product(dims,quality,flags,range(5)),1):
        n=w*h
        if pattern==0: raw=random.Random(479+q+w).randbytes(n)
        if pattern==1: raw=bytes([135])*n
        if pattern==2: raw=bytes(255*((j+j//w)%2) for j in range(n))
        if pattern==3: raw=bytes(range(256))*(n//256)+bytes(range(n%256))
        if pattern==4: raw=bytes(random.Random(i).choices([0,255],k=n))
        yield str(i),jpeg(w,h,raw,q,["-baseline",*args])
    for name,data,_ in cases():
        yield name,data


def check(d):
    targets={}
    for target in ("x86-64","aarch64"):
        exe=d/target
        sp.run([repo/"rill","build",repo/"apps/gray.rill","--target",target,"-o",exe],check=True)
        runner=[shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if target=="aarch64" else []
        targets[target]=[*runner,exe]
    passed=0
    for name,data in corpus():
        expected=sp.check_output(ref,input=data)
        for t,cmd in targets.items():
            p=sp.run(cmd,input=data,capture_output=True,timeout=10,cwd=d)
            if p.returncode or p.stdout!=expected:
                raise ValueError((name,t,p.returncode,p.stderr))
        passed+=1
    src=jpeg(17,9,bytes(range(153)),90,["-baseline"])
    scan=src.index(b"\xff\xda")+10
    bad=[src[:i] for i in range(len(src))]+[src[:i]+src[-2:] for i in range(scan,len(src)-2)]
    for i,data in enumerate(bad):
        for t,cmd in targets.items():
            p=sp.run(cmd,input=data,capture_output=True,timeout=10,cwd=d)
            if p.returncode!=1 or p.stdout:
                raise ValueError(("truncation",i,t,p.returncode,p.stderr))
    return dict(targets=list(targets),matched_each=passed,truncated_each=len(bad))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(check(Path(tmp)),indent=2))
