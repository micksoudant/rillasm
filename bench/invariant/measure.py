"""Measure invariant and load-dependent sums, Linux x86-64 AVX2."""
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BEFORE = "a0cc8f6b201e63157d56f5b9a2c3ac3601490b81"
VARIANTS = ("before", "after", "gcc")
COMPILE = """
from core import parse
from emit import assemble
import sys
print(assemble(parse(sys.stdin.read()), "avx2", sys.argv[1], 4), end="")
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def measure(before=BEFORE, cases="cases.rk"):
    src = (HERE/cases).read_bytes()
    report = dict(before=before, affinity=sorted(os.sched_getaffinity(0)), source=digest(src),
                  compiler=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                  assembly={}, samples={})
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for mod in ("core.py","emit.py","avx.py"):
            (d/mod).write_bytes(sp.check_output(["git","show",before+":compiler/"+mod],cwd=ROOT))
        for name in VARIANTS:
            compiler = d if name=="before" else ROOT/"compiler"
            backend = "gcc" if name=="gcc" else "direct"
            asm = sp.check_output([sys.executable,"-E","-S","-B","-c",COMPILE,backend],
                                  cwd=compiler,input=src)
            report["assembly"][name] = digest(asm)
            (d/(name+".s")).write_bytes(asm.replace(b"rill_",name.encode()+b"_"))
        sp.run(["gcc","-O2","-std=c11",HERE/"caller.c","before.s","after.s","gcc.s","-o","run"],
               cwd=d,check=True)
        for line in sp.check_output([d/"run"],timeout=60,text=True).splitlines():
            task,n,j,reps,ns = map(int,line.split())
            rows = report["samples"].setdefault(("repeat","control")[task],{}).setdefault(n,{})
            row = rows.setdefault(VARIANTS[j],dict(iterations=reps,batch_ns=[]))
            row["batch_ns"].append(ns)
    for task in report["samples"].values():
        for rows in task.values():
            for row in rows.values():
                xs = [n/row["iterations"] for n in row["batch_ns"]]
                row["median_ns"] = m = median(xs)
                row["mad_ns"] = median(abs(x-m) for x in xs)
    return report


if __name__=="__main__":
    if sys.argv[1:]==["--cancel"]:
        result = measure("b9347e0e0ac896768fa10873ee5b226d38e007c6","cancel.rk")
    else:
        result = measure()
    print(json.dumps(result,indent=2))
