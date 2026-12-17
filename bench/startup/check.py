"""Measure single-shot checks and the observed streaming build regression."""
from pathlib import Path
import json
import random
from statistics import median
import subprocess as sp
import sys
import tempfile
import time
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from portfolio import sha,setup,ROOT

def run(d,before,old):
    report=setup()
    report.update(method="Fresh processes in shuffled order after a warm-up, no cache. Require identical diagnostics and executables.")
    paths={"current":ROOT/"rill","before":before/"rill","old":old/"rill"}
    rng=random.Random(127)
    src=json.loads((here.parent/"ten/answers.json").read_text())[0]["tasks"]["4"][0]["source"]
    (d/"stream.rill").write_text(src)
    (d/"bad.rill").write_text(src.replace("write(b)","write(missing)"))
    for name,args in [("check",["check","stream.rill"]),("failure",["check","bad.rill","--json"]),
                      ("records",["check",ROOT/"apps/weather.rill","--json"]),
                      ("build",["build","stream.rill","--target","x86-64","-o","out"])]:
        keys=list(paths) if name in ("build","check") else ["current","before"]
        samples={k:[] for k in keys}
        reference=None
        for turn in range(16):
            rng.shuffle(keys)
            for k in keys:
                (d/"out").unlink(missing_ok=True)
                start=time.perf_counter_ns()
                p=sp.run([paths[k],*args],cwd=d,capture_output=True)
                elapsed=(time.perf_counter_ns()-start)/1e6
                if p.returncode!=int(name=="failure"): raise ValueError((k,p.stderr))
                payload=p.stdout+p.stderr
                if name=="build": payload+=(d/"out").read_bytes()
                if name=="records": payload=payload.replace(str(ROOT).encode(),b"REPO")
                if reference is None: reference=payload
                if reference!=payload: raise ValueError((name,k,payload[:120],reference[:120]))
                if turn: samples[k].append(elapsed)
        row=dict(name=name,samples_ms=samples,output=sha(reference),
                 median_ms={k:median(v) for k,v in samples.items()},
                 mad_ms={k:median(abs(x-median(v)) for x in v) for k,v in samples.items()})
        print(name,row["median_ms"],file=sys.stderr)
        report["results"].append(row)
    return report

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp),*(Path(x).resolve() for x in sys.argv[1:])),indent=2))
