"""Fresh standalone compiles and matched end-to-end file runs of two byte filters."""
import hashlib
import json
import os
from pathlib import Path
import platform
import random
from statistics import median
import subprocess as sp
import tempfile
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REV="b9347e0e0ac896768fa10873ee5b226d38e007c6"
EXT={"rill":"rk","rust":"rs","go":"go"}
TABLES={
    "rot13":bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                            b"NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm"),
    "posterize":bytes([0]*64+[85]*64+[170]*64+[255]*64),
}
RUST=["rustc","-O","-C","codegen-units=1","-C","strip=symbols","-C","panic=abort",
      "-C","link-arg=-fuse-ld=bfd"]
GO=["go","build","-buildvcs=false","-ldflags=-s -w"]
SIZES=(0,4096,8*1024*1024+37,64*1024*1024+37)


def digest(x):
    return hashlib.sha256(x).hexdigest()


def control(folder):
    archive=sp.check_output(["git","archive",REV,"rill","compiler","demos"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",folder],input=archive,check=True)
    return folder/"rill"


def setup():
    os.environ.update(GOAMD64="v1",GOPROXY="off",GOTOOLCHAIN="local",GOFLAGS="",GOENV="off",
                      CGO_ENABLED="0",GOMAXPROCS="1")
    return dict(revision=REV,cpu=next(line.split(":",1)[1].strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
        affinity=sorted(os.sched_getaffinity(0)),python=platform.python_version(),
        rust=sp.check_output(["rustc","--version"],text=True).strip(),
        go=sp.check_output(["go","version"],text=True).strip(),
        gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
        ld=sp.check_output(["ld","--version"],text=True).splitlines()[0])


def stats(xs):
    mid=median(xs)
    return dict(median=mid,mad=median(abs(x-mid) for x in xs),samples=xs)


def series(count,rng,measure):
    rows={k:[] for k in EXT}
    for i in range(count+1):
        keys=list(rows)
        rng.shuffle(keys)
        for k in keys:
            ns=measure(k,i)
            if i:
                rows[k].append(ns/1e6)
    return {k:stats(xs) for k,xs in rows.items()}


def tokens(src):
    js="""const tok=require("js-tiktoken"),s=JSON.parse(require("fs").readFileSync(0,"utf8")),d={};
    for (const name of ["o200k_base","cl100k_base"]){
    const t=tok.getEncoding(name); d[name]=Object.fromEntries(Object.entries(s).map(([k,v])=>[k,t.encode(v).length]))}
    console.log(JSON.stringify(d))"""
    return json.loads(sp.check_output(["node","-e",js],input=json.dumps(src).encode()))


def measure(d,seed,tuned):
    report=setup()
    driver=control(d)
    report.update(order_seed=seed,tuned=tuned,script=digest(Path(__file__).read_bytes()),tasks={})
    rng=random.Random(seed)
    data=random.Random(217).randbytes(max(SIZES))
    for n in SIZES:
        (d/str(n)).write_bytes(data[:n])
    report["input"]=digest(data)
    for name,table in TABLES.items():
        src={k:((d/"demos" if k=="rill" else HERE/"tuned" if tuned else HERE)/f"{name}.{ext}").read_text()
             for k,ext in EXT.items()}
        task=report["tasks"][name]=dict(source={k:digest(x.encode()) for k,x in src.items()},
            tokens=tokens(src),binary_bytes={},run_ms={})
        programs={}
        def build(k,i):
            folder=d/f"{name}-{i}-{k}"
            folder.mkdir()
            path=folder/f"filter.{EXT[k]}"
            # Distinct source and output locations. Do not rely on a previously linked binary.
            path.write_text(src[k]+("\n"*i if k=="rill" else f"// build {i}\n"))
            app=folder/"app"
            cmd={"rill":[driver,"build",path,"-o",app],
                 "rust":[*RUST,path,"-o",app],"go":[*GO,"-o",app,path]}[k]
            start=perf_counter_ns()
            sp.run(cmd,check=True,cwd=folder)
            elapsed=perf_counter_ns()-start
            if sp.check_output([app],input=bytes(range(256))*257)!=table*257:
                raise ValueError((k,name,i))
            programs[k]=app
            task["binary_bytes"][k]=app.stat().st_size
            return elapsed

        task["build_ms"]=series(9,rng,build)
        for n in SIZES:
            expected=data[:n].translate(table)
            dest=d/"output"
            def execute(k,i):
                with open(d/str(n),"rb") as f,open(dest,"wb") as out:
                    start=perf_counter_ns()
                    sp.run([programs[k]],stdin=f,stdout=out,check=True)
                    elapsed=perf_counter_ns()-start
                if dest.read_bytes()!=expected:
                    raise ValueError((name,k,n,i))
                return elapsed
            task["run_ms"][str(n)]=dict(expected=digest(expected),timings=series(15,rng,execute))
    return report


if __name__=="__main__":
    import sys
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve(),int(sys.argv[1]),"--tuned" in sys.argv),indent=2))
