"""Exploratory post-trial build and native runtime checks. Compile the exact submitted text."""
import json
import random
import statistics
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
from study import compile_app,expected,here,sha

sys.path.insert(0,str(here.parent))
from portfolio import run_case, setup, text_bytes

def main():
    report=setup()
    report.update(rust=sp.check_output(["rustc","-V"],text=True).strip(),
                  go=sp.check_output(["go","version"],text=True).strip(),
                  build_method="Warm dependencies, fresh package and executable paths, shuffled five rounds after one warm-up. Includes file staging, RillASM expansion and compiler process. Go may reuse identical packages.")
    rng=random.Random(30119)
    rows=json.loads((here/"answers.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        commands={}
        builds={}
        ids=list(range(len(rows)))
        for turn in range(6):
            rng.shuffle(ids)
            for i in ids:
                row=rows[i]
                if row["host"]["passed"]!=34: raise ValueError("unscored submission")
                label=row["mode"]+str(i)
                folder=d/str(turn)/label
                folder.mkdir(parents=True)
                start=time.perf_counter_ns()
                exe=compile_app(row,folder)
                ms=(time.perf_counter_ns()-start)/1e6
                if turn: builds.setdefault(label,[]).append(ms)
                commands[label]=[exe]
                report["linked_text"][label]=text_bytes(exe)
        report["builds"]={k:dict(samples_ms=v,median_ms=statistics.median(v)) for k,v in sorted(builds.items())}
        n=8388608
        for tag,data in [("uniform",rng.randbytes(n)),("skew",b"X"*n),("short",rng.randbytes(16383))]:
            result=run_case(d,tag,data,commands,9)
            if result["output"]!=sha(expected(data)): raise ValueError(tag)
            report["results"].append(result)
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
