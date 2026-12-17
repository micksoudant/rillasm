"""Measure identical byte-at-a-time programs on valid complete stdin streams."""
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from portfolio import ROOT,setup,text_bytes,run_case,sha

def measure(d,before):
    result=setup()
    result["control"]="93d63a9"
    src=here/"sum.rill"
    result["source"]=sha(src.read_bytes())
    commands={}
    for k,path in [("before",before),("current",ROOT)]:
        exe=d/k
        sp.run([path/"rill","build",src,"--target","x86-64","-o",exe],check=True)
        commands[k]=[exe]
        result["linked_text"][k]=text_bytes(exe)
    for n in (8193,16*1024*1024):
        data=random.Random(n).randbytes(n)
        row=run_case(d,"sum",data,commands,rounds=15)
        if row["output"]!=sha(f"{sum(data)}\n".encode()): raise ValueError(n)
        print(n,row["median_ms"],file=sys.stderr)
        result["results"].append(row)
    return result

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp),Path(sys.argv[1]).resolve()),indent=2))
