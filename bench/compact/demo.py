"""Audit the motion demo. Requires x86-64 AVX2, ARM cross tools, QEMU and js-tiktoken."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import shutil
from statistics import median
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FORMS={"ordinary":(ROOT/"rill", HERE/"motion.rill"), "compact":(ROOT/"rill-k", HERE/"motion.rk")}
ROUTES={"x86":("x86-64","gcc"), "direct":("avx2","direct"), "arm":("aarch64","gcc")}


def output(*args):
    return sp.check_output(args,cwd=ROOT,timeout=60)


def digest(data):
    return sha256(data).hexdigest()


def sources():
    js="""const tok=require("js-tiktoken");
    let text=require("fs").readFileSync(0,"utf8"), out={};
    for (let k of ["o200k_base","cl100k_base"]) out[k]=tok.getEncoding(k).encode(text).length;
    console.log(JSON.stringify(out));"""
    report={}
    for name,(_,path) in FORMS.items():
        data=path.read_bytes()
        counts=json.loads(sp.check_output(["node","-e",js],input=data,cwd=ROOT))
        report[name]=dict(source=digest(data),bytes=len(data),tokens=counts)
    return report


def pgm():
    # Compute the two exposed strips by geometry, independently of the lane formulas.
    image=bytearray(b"P5\n640 360\n255\n")
    for row in range(360):
        for col in range(640):
            shade=(24+(col+row)//10)//2
            if 140<=row<220:
                if 256<=col<283 or 336<=col<363:
                    shade=255
                elif 283<=col<336:
                    shade=112
            image.append(shade)
    return image


def emit(form,tag):
    cli,path=FORMS[form]
    target,backend=ROUTES[tag]
    return output(cli,"asm",path,"--target",target,"--backend",backend,"--unroll","4")


def same(items):
    values=list(items)
    if any(v!=values[0] for v in values):
        raise ValueError("representations diverged")
    return values[0]


def verify(folder,emulator):
    for cli,path in FORMS.values():
        output(cli,"check",path)
    header=same(output(cli,"header",path) for cli,path in FORMS.values())
    (folder/"motion.h").write_bytes(header)
    image=pgm()
    report=dict(header=digest(header),pgm=digest(image),routes={})
    for tag in ROUTES:
        assembly=same(emit(form,tag) for form in FORMS)
        source=folder/(tag+".s")
        source.write_bytes(assembly)
        binary=folder/tag
        cross=tag=="arm"
        cc=["aarch64-linux-gnu-gcc","-static"] if cross else ["gcc"]
        output(*cc,"-O2","-I",folder,HERE/"motion.c",source,"-o",binary)
        runner=[emulator,binary] if cross else [binary]
        verdict=output(*runner).decode().strip()
        if verdict!="4320 changed pixels, 793 oracle cases passed" or output(*runner,"--pgm")!=image:
            raise ValueError((tag,verdict))
        report["routes"][tag]=dict(assembly=digest(assembly),linked_bytes=binary.stat().st_size,verdict=verdict)
    return report


def stats(xs):
    m=median(xs)
    return dict(median=m,mad=median(abs(x-m) for x in xs),samples=xs)


def measure(folder,verified,seed):
    rng=random.Random(seed)
    jobs=[(tag,form) for tag in ("x86","direct") for form in FORMS]
    runs=["x86","direct"]
    builds={tag+"-"+form:[] for tag,form in jobs}
    times={tag:[] for tag in runs}
    for _ in range(11):
        rng.shuffle(jobs)
        rng.shuffle(runs)
        for tag,form in jobs:
            start=perf_counter_ns()
            assembly=emit(form,tag)
            elapsed=perf_counter_ns()-start
            if digest(assembly)!=verified["routes"][tag]["assembly"]:
                raise ValueError((tag,form))
            builds[tag+"-"+form].append(elapsed/1e6)
        for tag in runs:
            times[tag].append(float(output(folder/tag,"--bench"))/1000)
    return dict(build_ms={k:stats(v) for k,v in builds.items()},
                frame_us={k:stats(v) for k,v in times.items()})


def main():
    cpu=int(sys.argv[1]) if len(sys.argv)>1 else min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    proc=Path("/proc/cpuinfo").read_text()
    if " avx2 " not in proc or platform.machine()!="x86_64":
        raise RuntimeError("Requires x86-64 with AVX2")
    emulator=shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")
    if not emulator:
        raise RuntimeError("Install QEMU for AArch64")
    tools=dict(cpu=cpu,model=next(line.split(":")[1].strip() for line in proc.splitlines()
               if line.startswith("model name")),python=platform.python_version(),
               gcc=output("gcc","-dumpfullversion").decode().strip(),
               cross=output("aarch64-linux-gnu-gcc","-dumpfullversion").decode().strip(),
               qemu=output(emulator,"--version").decode().splitlines()[0])
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        report=verify(folder,emulator)
        data=dict(tools=tools,sources=sources(),checks=report,
                  series={s:measure(folder,report,s) for s in (711,2204)})
    print(json.dumps(data,indent=2))


if __name__=="__main__":
    main()
