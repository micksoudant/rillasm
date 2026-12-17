"""Interleaved command timings with byte/status verification and linked code size."""
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess as sp
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
def sha(b):
    return hashlib.sha256(b).hexdigest()


def compile_app(target,name,d,root=ROOT,folder="apps"):
    exe=d/f"{name}-{target}-{root.name}"
    sp.run([root/"rill","build",root/f"{folder}/{name}.rill","--target",target,"-o",exe],check=True)
    return exe


def text_bytes(exe):
    return int(next(line.split()[1] for line in sp.check_output(["size","-A",exe],text=True).splitlines()
                    if line.split() and line.split()[0]==".text"))


def run_case(d,name,fixture,commands,rounds=7,status=0):
    file=d/"in"
    file.write_bytes(fixture)
    result=d/"out"
    def run(argv):
        with file.open("rb") as src,result.open("wb") as dst:
            t=time.perf_counter_ns()
            p=sp.run(argv,stdin=src,stdout=dst,stderr=sp.PIPE,cwd=d,timeout=120)
            ms=(time.perf_counter_ns()-t)/1e6
        if p.returncode!=status: raise ValueError((argv,p.returncode,p.stderr[:300]))
        return ms
    order=list(commands)
    samples={k:[] for k in order}
    digest=None
    for key in order:
        run(commands[key])
        h=sha(result.read_bytes())
        if digest and digest!=h: raise ValueError((name,key,"output mismatch",digest,h))
        digest=h
    rng=random.Random(813)
    for _ in range(rounds):
        rng.shuffle(order)
        for k in order:
            samples[k].append(run(commands[k]))
            if sha(result.read_bytes())!=digest: raise ValueError((name,k,"timed output mismatch"))
    lengths=result.stat().st_size
    return dict(name=name,bytes=len(fixture),input=sha(fixture),output=digest,output_bytes=lengths,status=status,
                mad_ms={k:statistics.median(abs(x-statistics.median(v)) for x in v) for k,v in samples.items()},
                median_ms={k:statistics.median(v) for k,v in samples.items()},samples_ms=samples)


def setup():
    cpu=sorted(os.sched_getaffinity(0))[0]
    os.sched_setaffinity(0,{cpu})
    os.environ.pop("POSIXLY_CORRECT",None)
    os.environ["LC_ALL"]="C"
    return dict(cpu=next(l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),
                logical_cpu=cpu,gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                method="warm file stdin and regular file stdout, fresh process, shuffled order, no fsync",
                linked_text={},results=[])


def add(report,d,tag,data,ref,args=(),targets=("portable","dispatch")):
    cmds={"original":ref}
    report["linked_text"][tag]={}
    for t in targets:
        exe=compile_app(t,tag,d)
        report["linked_text"][tag][t]=text_bytes(exe)
        cmds[t]=[exe,*args]
    report["results"].append(run_case(d,tag,data,cmds))


def main():
    report=setup()
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        rng=random.Random(45)
        row=b"OKAY,"+b"a"*58+b","+b"b"*63+b"\n"
        data=((b"ERR!"+row[4:])+row*99)*2000
        add(report,d,"wc",data,["wc","-lwc"])
        add(report,d,"grep",data,["grep","-aFc","ERR"],["ERR"])
        add(report,d,"cut",data,["cut","-d,","-f1,3"],["-d,","-f1,3"])
        add(report,d,"transpose",b"P6\n2049 2047\n255\n"+rng.randbytes(2049*2047*3),["pamflip","-transpose"])
        add(report,d,"life",b"P4\n2048 2048\n"+rng.randbytes(2048*256),["pbmlife"])
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
