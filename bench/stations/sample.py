"""Sample the unmodified record implementation on controlled key distributions."""
from pathlib import Path
import collections
import json
import random
import subprocess as sp
import tempfile

here=Path(__file__).resolve().parent
repo=here.parents[1]


def fixture(names, count, seed):
    rng=random.Random(seed)
    temps=[f"{'-' if i<0 else ''}{abs(i)//10}.{abs(i)%10}\n".encode() for i in range(-999,1000)]
    keys=[key.encode()+b";" for key in names]
    return b"".join(rng.choice(keys)+rng.choice(temps) for _ in range(count))


def profile(d):
    code=sp.check_output([repo/"rill","c",here/"records.rill","--target","x86-64"],text=True)
    (d/"wx.c").write_text(code)
    sp.run(["gcc","-O3","-std=c11","-ffp-contract=off","-fno-semantic-interposition",
            "-fno-asynchronous-unwind-tables","-march=x86-64","-ffunction-sections",
            "-fdata-sections","-Wl,--gc-sections","-g","-no-pie","wx.c",here.parent/"jpeg/sample.c",
            "-o","wx"],cwd=d,check=True)
    results={}
    for name,keys,n,trials in [("short",[f"S{i}" for i in range(413)],300000,70),
                               ("varied",["Station"+str(i) for i in range(4096)],500000,15),
                               ("same_ends",[f"12345678{i:04d}ABCDEFGH" for i in range(1024)],30000,24)]:
        data=fixture(keys,n,124)
        (d/"input").write_bytes(data)
        pcs=[]
        with (d/"out").open("wb") as out:
            for _ in range(trials):
                p=sp.run([d/"wx",d/"input"],stdout=out,stderr=sp.PIPE,check=True)
                pcs.extend(p.stderr.split())
        if not pcs: raise ValueError("no samples")
        rows=sp.check_output(["addr2line","-f","-e",d/"wx"],input=b"\n".join(pcs)+b"\n").decode().splitlines()
        hits=collections.Counter()
        for func,loc in zip(rows[::2],rows[1::2]):
            line=loc.split(":")[-1].split()[0]
            text=code.splitlines()[int(line)-1].strip() if line.isdigit() and "wx.c:" in loc else ""
            hits[(func,line,text)]+=1
        results[name]=dict(samples=len(pcs),functions=collections.Counter(rows[::2]),
                          top=[dict(function=f,line=l,code=t,hits=m) for (f,l,t),m in hits.most_common(10)])
    return results


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(profile(Path(tmp)),indent=2))
