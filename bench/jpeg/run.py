"""Measure the shipped decoder against the pinned baseline, ablations and djpeg."""
from pathlib import Path
import json
import random
import statistics
import subprocess as sp
import sys
import tempfile
import time
from profile import baseline, here, jpeg, ref, repo
sys.path.insert(0,str(repo/"bench"))
from portfolio import run_case, setup, sha, text_bytes


def cases():
    rng = random.Random(652)
    # Recreate the exact state after the LZ4 fixtures in bench/more.py.
    rng.randbytes(1024)
    rng.randbytes(16777216)
    w, h = 1025, 1023
    for name, raw in [("flat", bytes([128])*(w*h)), ("texture", rng.randbytes(w*h))]:
        for q in (50, 90, 98):
            yield name+str(q), jpeg(w, h, raw, q), w*h
    w, h = 1537, 1009
    rng = random.Random(736419)
    ramp = bytes((x//7 + y//5) % 256 for y in range(h) for x in range(w))
    mixed = bytes(min(255, max(0, v + rng.randrange(-18, 19))) for v in ramp)
    for name, raw, q in [("ramp",ramp,75),("mixed",mixed,87),("noise",rng.randbytes(w*h),99)]:
        yield name, jpeg(w, h, raw, q, ("-optimize",)), w*h
    yield "tiny", jpeg(17, 9, bytes(range(153)), 90), 153


def prepare(d):
    baseline(d)
    old = d/"apps/gray.rill"
    if old.read_bytes() != (here/"baseline.rill").read_bytes():
        raise ValueError("baseline changed")
    new = repo/"apps/gray.rill"
    if sp.check_output([d/"rill","header",old]) != sp.check_output([repo/"rill","header",new]):
        raise ValueError("public ABI changed")
    # Keep only the endian spelling change, including the original guard.
    plain = d/"endian.rill"
    plain.write_text(new.read_text().split("def amplitude")[0]+"def amplitude"+old.read_text().split("def amplitude")[1])
    # Isolate the small prefix table from all other changes.
    full = d/"full.rill"
    s = new.read_text()
    s = s[:s.index("    fast:")]+s[s.index("    pixels="):]
    s = s[:s.index("                sym=u64(fast")]+"                sym=u64(load32(tables,(ac+prefix)*4))\n"+s[s.index("                if sym>>16:"):]
    full.write_text(s)
    return dict(old=old,endian=plain,full=full,current=new)


def measure(d):
    report = setup()
    paths = prepare(d)
    report["djpeg"] = sp.check_output(["djpeg","-version"],stderr=sp.STDOUT,text=True).strip()
    report["sources"] = {k:sha(p.read_bytes()) for k,p in paths.items()}
    report["build_ms"] = {k:[] for k in paths}
    commands = {"djpeg":ref}
    sp.run(["gcc","-O2",here/"rss.c","-o",d/"rss"],check=True)
    order = list(paths)
    rng = random.Random(82557)
    for i in range(8):
        rng.shuffle(order)
        for key in order:
            compiler = (d if key=="old" else repo)/"rill"
            exe = d/(key+str(i))
            start = time.perf_counter_ns()
            sp.run([compiler,"build",paths[key],"--target","x86-64","-o",exe],check=True)
            ms = (time.perf_counter_ns()-start)/1e6
            if i:
                report["build_ms"][key].append(ms)
            commands[key]=[exe]
            report["linked_text"][key]=text_bytes(exe)
    prior = {r["name"].split("/")[1]:r for r in json.loads((repo/"bench/more.json").read_text())["results"]
             if r["name"].startswith("gray/")}
    for label, src, pixels in cases():
        row=run_case(d,label,src,commands,rounds=15)
        if label in prior and any(prior[label][k]!=row[k] for k in ("input","output")):
            raise ValueError("historical hash mismatch")
        row["megapixels_s"]={k:pixels/1000/t for k,t in row["median_ms"].items()}
        row["p90_ms"]={k:sorted(v)[13] for k,v in row["samples_ms"].items()}
        row["rss_kib"]={}
        for key,cmd in commands.items():
            samples=[]
            for _ in range(3):
                with (d/"in").open("rb") as f:
                    p=sp.run([d/"rss",*cmd],stdin=f,capture_output=True,check=True)
                    if sha(p.stdout)!=row["output"]:
                        raise ValueError("RSS check failed")
                    samples.append(int(p.stderr))
            row["rss_kib"][key]=samples
        report["results"].append(row)
    report["median_build_ms"]={k:statistics.median(v) for k,v in report["build_ms"].items()}
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp)),indent=2))
