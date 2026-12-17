"""Opt-in AVX2 byte energy against direct SSE2, AVX2 GCC and AVX2 Rust."""
import json
from pathlib import Path
import random
import shutil
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure import BASE, DEMO, ROOT, compilers, digest, stats
from streams import expected, series
from compare import tokens, setup, RUST


AVX=["--target","avx2"]
PROGRAMS={"sse2":[],"gcc_avx":[*AVX,"--backend","gcc"],"avx4":AVX}
SIZES=(0,65536,8*1024**2+37,64*1024**2+37)
FILES=[DEMO,HERE/"avx.rs",HERE/"run.py",HERE.parent/"caller.c",HERE.parent/"measure.py",
       HERE.parent/"streams.py",HERE.parents[1]/"peers/compare.py",
       *(ROOT/"compiler"/p for p in ("energy_avx.py","emit.py","sum_x86.py"))]


def driver(d):
    app=compilers(d)["direct"]
    for p in ("emit.py","energy_avx.py"):
        shutil.copyfile(ROOT/"compiler"/p,app.parent/"compiler"/p)
    return app


def kernels(app):
    flags={**PROGRAMS,**{f"avx{u}":[*AVX,"--unroll",str(u)] for u in (1,2,8)}}
    for key,args in flags.items():
        asm=sp.check_output([app,"asm",DEMO,*args],text=True)
        if asm!=sp.check_output([ROOT/"rill","asm",DEMO,*args],text=True):
            raise ValueError(f"{key} checkout drift")
        yield key,asm
        if key!="avx4":
            continue
        # Probe different ways to zero-extend the same 64 input bytes.
        head,rest=asm.split(".Lloop:\n")
        body,tail=rest.split("    add rdi, 64\n")
        unpack=body.replace("vpsrlw ymm9, ymm8, 8","vpunpckhbw ymm9, ymm8, ymm10")
        unpack=unpack.replace("vpand ymm8, ymm8, ymm10","vpunpcklbw ymm8, ymm8, ymm10")
        zero="    vpxor xmm11, xmm11, xmm11\n"
        yield "unpack",head+zero+".Lloop:\n"+unpack.replace("ymm10","ymm11")+"    add rdi, 64\n"+tail
        widen="".join(f"""    vpmovzxbw ymm8, [rdi+{16*i}]
    vpmaddwd ymm8, ymm8, ymm8
    vpaddd ymm{i}, ymm{i}, ymm8
""" for i in range(4))
        yield "widen",head+".Lloop:\n"+widen+"    add rdi, 64\n"+tail


def objects(d,app):
    arms=dict(kernels(app))
    sizes={}
    for name,asm in arms.items():
        obj=d/(name+".o")
        sp.run(["as","--64","-o",obj,"-"],input=asm.replace("rill_main",name),text=True,check=True)
        sizes[name]=int(sp.check_output(["size",obj]).splitlines()[1].split()[0])
    return dict(text_bytes=sizes,assembly={k:digest(v.encode()) for k,v in arms.items()})


def loops(d,app):
    info=objects(d,app)
    arms=list(info["assembly"])
    names=", ".join(arms)
    (d/"variants.h").write_text(f"extern energy {names};\nstatic energy *const variants[] = {{{names}}};\n")
    sp.run(["gcc","-O2","-I",d,HERE.parent/"caller.c",*(d/(k+".o") for k in arms),
            "-o",d/"run"],check=True)
    rows={}
    for line in sp.check_output([d/"run"],text=True).splitlines():
        n,j,reps,ns=map(int,line.split())
        rows.setdefault(n,{}).setdefault(arms[j],[]).append(ns/reps)
    info["ns_per_call"]={n:{k:stats(v) for k,v in r.items()} for n,r in rows.items()}
    return info


def measure(d,seed):
    info=setup()
    del info["revision"]
    app=driver(d)
    source={**dict.fromkeys(PROGRAMS,DEMO.read_text()),"rust_avx":(HERE/"avx.rs").read_text()}
    rng=random.Random(seed)
    info.update(baseline=BASE,order_seed=seed,sources={p.name:digest(p.read_bytes()) for p in FILES},
                tokens=tokens(source),binary_bytes={},run_ms={},**loops(d,app))
    apps={}
    check=bytes(range(256))*257
    reference=expected(check)

    def build(key,i):
        folder=d/f"src-{key}-{i}"
        folder.mkdir()
        exe=folder/"app"
        if key=="rust_avx":
            path=folder/"avx.rs"
            path.write_text(source[key]+f"// build {i}\n")
            cmd=[*RUST,"-C","target-feature=+avx2",path,"-o",exe]
        else:
            path=folder/"energy.rk"
            path.write_text(source[key]+"\n"*i)
            cmd=[app,"build",path,*PROGRAMS[key],"-o",exe]
        start=perf_counter_ns()
        sp.run(cmd,check=True,cwd=folder)
        ns=perf_counter_ns()-start
        if sp.check_output([exe],input=check)!=reference:
            raise ValueError((key,i))
        apps[key]=exe
        info["binary_bytes"][key]=exe.stat().st_size
        return ns

    info["build_ms"]=series(9,rng,source,build)
    for exe in apps.values():
        for data in (b"",b"\xff",b"\xff"*131073):
            if sp.check_output([exe],input=data)!=expected(data):
                raise ValueError("unexpected stream result")
    data=random.Random(67).randbytes(max(SIZES))
    path,dest=d/"data",d/"output"
    for n in SIZES:
        path.write_bytes(data[:n])
        answer=expected(data[:n])

        def execute(key,i):
            with path.open("rb") as f, dest.open("wb") as g:
                start=perf_counter_ns()
                sp.run([apps[key]],stdin=f,stdout=g,check=True)
                ns=perf_counter_ns()-start
            if dest.read_bytes()!=answer:
                raise ValueError((n,key,i))
            return ns

        info["run_ms"][str(n)]=dict(input=digest(data[:n]),expected=answer.decode(),
                                    timings=series(15,rng,source,execute))
    return info


if __name__=="__main__":
    if "avx2" not in Path("/proc/cpuinfo").read_text().split():
        sys.exit("This trial executes AVX2")
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve(),int(sys.argv[1])),indent=2))
