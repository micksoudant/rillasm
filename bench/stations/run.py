"""Interleave builds and verified regular-file weather trials on a single logical CPU."""
import json
import random
import statistics as st
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
from sample import here, repo, fixture
sys.path.insert(0,str(repo/"bench"))
from portfolio import setup, text_bytes, run_case, sha
from migrations import weather


def stages():
    base=(here/"baseline.rill").read_text()
    records=(here/"records.rill").read_text()
    batch=records.replace('    say("{")','    batch()\n    say("{")')
    current=(repo/"apps/weather.rill").read_text()
    project=(repo/"examples/projects/weather.rill").read_text()
    start='            neg='
    end='            while True:'
    checked=current[:current.index(start)]+records[records.index(start):records.index(end)]+current[current.index(end):]
    return dict(baseline=base,records=records,batch=batch,checked=checked,current=current,project=project)


def inputs():
    yield "historical",weather()*100
    yield "short",fixture([f"S{i}" for i in range(413)],1000000,124)
    yield "same_ends",fixture([f"12345678{i:04d}ABCDEFGH" for i in range(1024)],30000,124)
    yield "new_mixed",fixture([("Åβ🌐"[i%3]*(1+i%19))+str(i) for i in range(1253)],800000,82351)
    yield "new_middle",fixture([f"NorthSite{i:05d}"+'x'*80+"南北" for i in range(739)],25000,145)


def measure(d):
    report=setup()
    programs=stages()
    keys=list(programs)
    samples={k:[] for k in keys}
    commands={k:[d/k] for k in keys}
    report.update(target="x86-64",sources={k:sha(s.encode()) for k,s in programs.items()},
                  build_ms=samples,executable_bytes={})
    for k,s in programs.items():
        (d/(k+".rill")).write_text(s)
    rng=random.Random(920)
    for i in range(8):
        rng.shuffle(keys)
        for k in keys:
            exe=d/k
            exe.unlink(missing_ok=True)
            t=time.perf_counter_ns()
            sp.run([repo/"rill","build",d/(k+".rill"),"--target","x86-64","-o",exe],check=True)
            ms=(time.perf_counter_ns()-t)/1e6
            if i: samples[k].append(ms)
    report["median_build_ms"]={k:st.median(v) for k,v in samples.items()}
    for k in keys:
        report["linked_text"][k]=text_bytes(d/k)
        report["executable_bytes"][k]=(d/k).stat().st_size
    sp.run(["gcc","-O2",here.parent/"jpeg/rss.c","-o",d/"rss"],check=True)
    for tag,data in inputs():
        row=run_case(d,tag,data,commands,11)
        row["peak_kib"]={}
        for k in keys:
            with (d/"in").open("rb") as inp:
                p=sp.run([d/"rss",d/k],stdin=inp,capture_output=True,check=True)
            if sha(p.stdout)!=row["output"]: raise ValueError((tag,k,"rss"))
            row["peak_kib"][k]=int(p.stderr)
        report["results"].append(row)
        print(tag,row["median_ms"],file=sys.stderr,flush=True)
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp)),indent=2))
