"""Revisit the mixed-export slowdown with one common caller per target."""
import json
import os
from pathlib import Path
import platform
import subprocess as sp
import tempfile
from time import perf_counter_ns

from probe import REV, ROOT, SOURCES, digest, stats


def compare(d,target,caller):
    arms={"old":(d/"rill","mixed"),"new":(ROOT/"rill","mixed"),"alone":(ROOT/"rill","alone")}
    report=dict(code={},ns={})
    for name,(driver,key) in arms.items():
        asm=sp.check_output([driver,"asm","-","--target",target],input=SOURCES[key].encode())
        obj=d/(name+".o")
        sp.run(["as","--64","-o",obj,"-"],input=asm.replace(b"rill_",name.encode()+b"_"),check=True)
        nm=sp.check_output(["nm","-S","--defined-only",obj],text=True).splitlines()
        exports={s.split()[3]:s.split()[:2] for s in nm if " T " in s}
        assert set(exports)=={name+"_main"}|({name+"_dot"} if key=="mixed" else set())
        start,size=(int(s,16) for s in exports[name+"_main"])
        sp.run(["objcopy","-O","binary","-j",".text",obj,d/"text"],check=True)
        text=(d/"text").read_bytes()
        body=text[start:start+size]
        assert len(body)==size>0
        report["code"][name]=dict(assembly=digest(asm),main=digest(body),bytes=size)
    assert report["code"]["new"]["main"]==report["code"]["alone"]["main"]
    # Rotating order within a run, opposite link and rotation order in the repeat.
    names=list(arms)
    for trial in ("first","repeat"):
        args=", ".join(k+"_main" for k in names)
        (d/"variants.h").write_text(f"extern energy {args};\nstatic energy *const variants[] = {{{args}}};\n")
        sp.run(["gcc","-O2","-I",d,caller,*(d/(k+".o") for k in names),"-o",d/"run"],check=True)
        rows={}
        for line in sp.check_output([d/"run"],text=True).splitlines():
            n,j,reps,ns=map(int,line.split())
            rows.setdefault(n,{}).setdefault(names[j],[]).append(ns/reps)
        report["ns"][trial]={n:{k:stats(xs) for k,xs in row.items()} for n,row in rows.items()}
        names.reverse()

    # Build outside kernel timing. Rotate three fresh outputs after one warmup.
    data=bytes(range(256))*257
    expected=f"{sum(v*v for v in data)}\n".encode()
    builds={k:[] for k in names}
    for i in range(10):
        for name in names:
            driver,key=arms[name]
            exe=d/"app"
            cmd=[driver,"build","-","--target",target,"-o",exe]
            start=perf_counter_ns()
            sp.run(cmd,input=SOURCES[key].encode(),check=True)
            elapsed=perf_counter_ns()-start
            if sp.check_output([exe],input=data)!=expected:
                raise ValueError((target,name))
            exe.unlink()
            if i:
                builds[name].append(elapsed/1e6)
        names=names[1:]+names[:1]
    report["build_ms"]={k:stats(xs) for k,xs in builds.items()}
    return report


def measure(d):
    archive=sp.check_output(["git","archive",REV,"rill","compiler","bench/energy/caller.c"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    caller=d/"bench/energy/caller.c"
    files=[ROOT/"rill",*sorted((ROOT/"compiler").glob("*")),Path(__file__).resolve()]
    return dict(control=REV,sources=SOURCES,caller=digest(caller.read_bytes()),
                checkout={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in files if p.is_file()},
                cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name")),
                affinity=sorted(os.sched_getaffinity(0)),python=platform.python_version(),
                gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                targets={target:compare(d,target,caller) for target in ("x86-64","avx2")})


if __name__=="__main__":
    if platform.machine()!="x86_64" or "avx2" not in Path("/proc/cpuinfo").read_text().split():
        raise SystemExit("Requires Linux x86-64 with AVX2.")
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve()),indent=2))
