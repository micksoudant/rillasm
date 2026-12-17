"""Interleave the baseline and revised executables, checking every stdout."""
import json
import os
from pathlib import Path
import random
import subprocess as sp
import tempfile
from time import perf_counter_ns
from loop import BASE
from measure import ROOT, DEMO, DATA_SEED, SIZES, answer, digest, stats


def measure(d):
    archive=sp.check_output(["git","archive",BASE,"rill","compiler"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    programs={"before":d/"before","after":d/"after"}
    report=dict(before=BASE,affinity=sorted(os.sched_getaffinity(0)),programs={},run_ms={})
    for key,app in programs.items():
        driver=(d if key=="before" else ROOT)/"rill"
        sp.run([driver,"build",DEMO,"-o",app],check=True)
        report["programs"][key]=digest(app.read_bytes())
    raw=random.Random(DATA_SEED).randbytes(max(SIZES))
    for n in (16,65536,*SIZES[2:]):
        src,out=d/"input",d/"output"
        src.write_bytes(raw[:n])
        expected=answer(raw[:n])
        rows={key:[] for key in programs}
        for i in range(25):
            for key in (list(programs) if i%2 else list(reversed(programs))):
                with src.open("rb") as f, out.open("wb") as g:
                    start=perf_counter_ns()
                    sp.run([programs[key]],stdin=f,stdout=g,check=True)
                    ns=perf_counter_ns()-start
                if out.read_bytes()!=expected:
                    raise ValueError((n,key))
                if i:
                    rows[key].append(ns/1e6)
        report["run_ms"][n]={k:stats(v) for k,v in rows.items()}
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve()),indent=2))
