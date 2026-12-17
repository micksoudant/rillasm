"""Profile the original renderer with address samples, separately from timing."""
from pathlib import Path
import collections
import json
import subprocess as sp
import tempfile

here=Path(__file__).resolve().parent
repo=here.parents[1]


def profile(d,path):
    source=sp.check_output([repo/"rill","c",path,"--target","x86-64"],text=True)
    (d/"sky.c").write_text(source)
    sp.run(["gcc","-O3","-std=c11","-ffp-contract=off","-fno-semantic-interposition",
            "-fno-asynchronous-unwind-tables","-march=x86-64","-ffunction-sections",
            "-fdata-sections","-Wl,--gc-sections","-g","-no-pie","sky.c",here.parent/"jpeg/sample.c",
            "-lSDL3","-o","sky"],cwd=d,check=True)
    pcs=[]
    for _ in range(24):
        p=sp.run([d/"sky","--bench"],capture_output=True,check=True,text=True)
        if len(p.stdout.split())!=1200:
            raise ValueError("short run")
        pcs.extend(p.stderr.split())
    if not pcs:
        raise ValueError("no samples")
    rows=sp.check_output(["addr2line","-f","-i","-a","-e",d/"sky"],input="\n".join(pcs)+"\n",text=True)
    calls=collections.Counter()
    for entry in ("\n"+rows).split("\n0x")[1:]:
        chain=entry.splitlines()[1::2]
        calls["/".join(chain)]+=1
    if sum(calls.values())!=len(pcs):
        raise ValueError("incomplete symbolization")
    return dict(samples=len(pcs),stacks=dict(calls.most_common()))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(profile(Path(tmp),here/"baseline.rill"),indent=2))
