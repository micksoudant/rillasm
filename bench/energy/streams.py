"""Fresh builds and shuffled executable measurements on matched inputs."""
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

from measure import BASE, HERE, DEMO, compilers, digest, stats
from compare import tokens, setup, GO, RUST


def expected(data):
    # Evaluate an independent sum from the histogram, outside the timer.
    from collections import Counter
    return f"{sum(x*x*n for x,n in Counter(data).items())%(1<<64)}\n".encode()


def series(count,rng,keys,action):
    rows={key:[] for key in keys}
    keys=list(keys)
    for i in range(count+1):
        rng.shuffle(keys)
        for key in keys:
            elapsed=action(key,i)
            if i:
                rows[key].append(elapsed/1e6)
    return {k:stats(xs) for k,xs in rows.items()}


def run(d,seed):
    info=setup()
    del info["revision"]
    drivers=compilers(d)
    sources=dict(baseline=DEMO,direct=DEMO,rust=HERE/"energy.rs",
                 rust_sse2=HERE/"sse2.rs",go=HERE/"energy.go",go_unroll=HERE/"unroll.go")
    text={k:v.read_text() for k,v in sources.items()}
    files=[*sources.values(),HERE/"streams.py",HERE/"measure.py",
           HERE.parent/"peers/compare.py",drivers["direct"].parent/"compiler/sum_x86.py"]
    info.update(baseline=BASE,order_seed=seed,sources={p.name:digest(p.read_bytes()) for p in files},
                tokens=tokens(text),binary_bytes={},run_ms={})
    rng=random.Random(seed)
    programs={}
    check=bytes(range(256))*257
    reference=expected(check)

    def build(key,i):
        folder=d/f"src-{key}-{i}"
        folder.mkdir()
        app=folder/"app"
        path=folder/sources[key].name
        path.write_text(text[key]+("\n"*i if key in drivers else f"// build {i}\n"))
        if key in drivers:
            cmd=[drivers[key],"build",path,"-o",app]
        elif key in ("go","go_unroll"):
            cmd=[*GO,"-o",app,path]
        else:
            cmd=[*RUST,path,"-o",app]
        start=perf_counter_ns()
        sp.run(cmd,check=True,cwd=folder)
        elapsed=perf_counter_ns()-start
        if sp.check_output([app],input=check)!=reference:
            raise ValueError((key,i))
        programs[key]=app
        info["binary_bytes"][key]=app.stat().st_size
        return elapsed

    info["build_ms"]=series(9,rng,sources,build)
    for app in programs.values():
        for data in (b"",b"\xff",b"\xff"*131073):
            if sp.check_output([app],input=data)!=expected(data):
                raise ValueError("unexpected stream result")
    data=random.Random(67).randbytes(64*1024**2+37)
    path,dest=d/"data",d/"output"
    for n in (0,65536,8*1024**2+37,len(data)):
        path.write_bytes(data[:n])
        answer=expected(data[:n])

        def execute(key,i):
            with path.open("rb") as f, dest.open("wb") as g:
                start=perf_counter_ns()
                sp.run([programs[key]],stdin=f,stdout=g,check=True)
                ns=perf_counter_ns()-start
            if dest.read_bytes()!=answer:
                raise ValueError((n,key,i))
            return ns

        info["run_ms"][str(n)]=dict(input=digest(data[:n]),expected=answer.decode(),
                                    timings=series(15,rng,sources,execute))
    return info


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve(),int(sys.argv[1])),indent=2))
