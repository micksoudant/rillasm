"""Equivalent ABI-bearing check replies, including fresh process startup."""
import json
from pathlib import Path
import random
import subprocess as sp
import tempfile
from time import perf_counter_ns

from check import ROOT, BASE, compare, git


def run(d):
    old=d/"base"
    old.mkdir()
    sp.run(["tar","-xf","-","-C",old],input=git("archive",BASE,"rill","compiler"),check=True)
    inputs=[]
    for i in range(32):
        file=d/f"case{i}.rk"
        file.write_text(f"scale{i} xy=x*{i}+y\n")
        inputs.append(["check",str(file),"--json"])
    expected=[dict(ok=True,abi={f"scale{i}":f"uint32_t rill_scale{i}(const uint32_t *restrict v_x, const uint32_t *restrict v_y, uint64_t count)"}) for i in range(len(inputs))]

    def measure(mode,_):
        cmd=old/"rill" if mode=="base" else ROOT/"rill"
        start=perf_counter_ns()
        if mode=="batch":
            payload="".join(json.dumps(args)+"\n" for args in inputs)
            replies=sp.check_output([cmd,"batch"],input=payload,text=True).splitlines()
        else:
            replies=[sp.check_output([cmd,*args]) for args in inputs]
        elapsed=perf_counter_ns()-start
        if [json.loads(reply) for reply in replies]!=expected:
            raise ValueError(mode)
        return elapsed
    return dict(count=len(inputs),base=BASE,total=compare(["base","new","batch"],5,random.Random(91),measure))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
