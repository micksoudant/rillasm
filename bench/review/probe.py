"""Measure the cost of adding an unrelated export, without changing the compiler."""
import json
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"peers"))
from compare import digest, stats, tokens

REV="ac549d50b5a2da4fcafabee2c82579673527188f"
SOURCES={"alone":"u64=x*x\n","mixed":"u64=x*x\ndot xy=x*y\n"}
CANDIDATES={"flat":"u64=(x*3+1&255)*(x*3+1&255)\n","map":":=x*3+1\n",
            "sum":"u64=x*x\n","binding":"y:u8=x*3+1\nu64=y*y\n",
            "single":"./rill build a.rk -o p","pipeline":"./rill build a.rk b.rk -o p"}


def measure(d):
    # Reuse the archived driver even if future compiler changes remove this effect.
    archive=sp.check_output(["git","archive",REV,"rill","compiler","bench/energy/caller.c"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    caller=d/"bench/energy/caller.c"
    report=dict(revision=REV,cpu=next(line.split(":",1)[1].strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
        affinity=sorted(os.sched_getaffinity(0)),python=platform.python_version(),
        gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
        caller=digest(caller.read_bytes()),sources=SOURCES,candidates=CANDIDATES,
        tokens=tokens(CANDIDATES),assembly={},ns={})
    names=[]
    for target in ("x86-64","avx2"):
        for arm,source in SOURCES.items():
            name=target.replace("-","")+"_"+arm
            names.append(name)
            cmd=[d/"rill","asm","-","--target",target]
            asm=sp.check_output(cmd,input=source,text=True)
            direct=sp.run([*cmd,"--backend","direct"],input=source,text=True,capture_output=True)
            report["assembly"][name]=dict(sha256=digest(asm.encode()),
                direct=direct.returncode==0,has_pmaddwd="pmaddwd" in asm)
            # Isolate all exported symbols so the four objects can share one caller.
            sp.run(["as","--64","-o",d/(name+".o"),"-"],check=True,text=True,
                input=asm.replace("rill_main",name).replace("rill_dot",name+"_dot"))
    args=", ".join(names)
    (d/"variants.h").write_text(f"extern energy {args};\nstatic energy *const variants[] = {{{args}}};\n")
    sp.run(["gcc","-I",d,"-O2",caller,*(d/(k+".o") for k in names),"-o",d/"run"],check=True)
    for order in ("first","repeat"):
        rows={}
        for line in sp.check_output([d/"run"],text=True).splitlines():
            n,j,reps,ns=map(int,line.split())
            rows.setdefault(n,{}).setdefault(names[j],[]).append(ns/reps)
        report["ns"][order]={n:{k:stats(values) for k,values in groups.items()} for n,groups in rows.items()}
    return report


if __name__=="__main__":
    if platform.machine()!="x86_64" or "avx2" not in Path("/proc/cpuinfo").read_text().split():
        raise SystemExit("Requires Linux x86-64 with AVX2.")
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve()),indent=2))
