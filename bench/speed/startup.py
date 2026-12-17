"""Measure the 2.0 launcher and check path without code generation or linking."""
import json
from pathlib import Path
import random
from statistics import median
import subprocess as sp
from time import perf_counter_ns

root=Path(__file__).resolve().parents[2]
commands={"python":["python3","-E","-S","-B","-c","pass"],
          "version":["./rill","--version"],
          "check":["./rill","check","demos/rot13.rk"]}
values={name:[] for name in commands}
rng=random.Random(257)
for i in range(32):
    order=list(commands)
    rng.shuffle(order)
    for name in order:
        start=perf_counter_ns()
        out=sp.check_output(commands[name],cwd=root)
        elapsed=(perf_counter_ns()-start)/1e6
        if out!={"python":b"","version":b"RillASM 2.0.0-alpha.1\n","check":b"ok\n"}[name]:
            raise ValueError(name)
        if i:
            values[name].append(elapsed)
report={}
for key,xs in values.items():
    mid=median(xs)
    report[key]=dict(cmd=commands[key],median_ms=mid,mad_ms=median(abs(x-mid) for x in xs),samples_ms=xs)
print(json.dumps(report,indent=2))
