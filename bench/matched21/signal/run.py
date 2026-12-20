"""Reproduce the six retired one-file submissions. Trusted logs only."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure import build, digest, stats
from replay import ext, load
from tokens import count


def analyze():
    texts = []
    results = {}
    feedback = load(HERE/"feedback.json")
    for sid in range(1,7):
        events = load(HERE/f"{sid}.json")
        parts = {"instructions":(HERE/"prompt").read_text().rstrip().replace("ID",str(sid))}
        for event in events:
            verb = event["request"].split()[1]
            assert verb not in parts  # no retries in this cohort
            parts[verb] = "python3 work/probe.py "+event["request"]
            parts[verb+"_reply"] = event["reply"]
        parts["feedback"] = feedback[str(sid)]
        parts["source"] = events[-1]["source"]
        texts.extend(parts.values())
        results[sid] = dict(seconds=events[-1]["end"]-events[0]["begin"],
                            labels=list(parts), tokens={})
    sizes = count(texts)
    pos = 0
    for result in results.values():
        labels = result.pop("labels")
        for enc, values in sizes.items():
            detail = dict(zip(labels,values[pos:pos+len(labels)],strict=True))
            detail["total"] = sum(detail.values())-detail["source"]
            result["tokens"][enc] = detail
        pos+=len(labels)
    return results


def trial(folder, sid):
    source = load(HERE/f"{sid}.json")[-1]["source"]
    (folder/("signal."+ext(sid))).write_text(source)
    begin = perf_counter_ns()
    peak = build(sid,folder,["signal"])
    elapsed = (perf_counter_ns()-begin)/1e6
    obj = folder/"signal.o"
    symbols = sp.check_output(["nm","-g","--defined-only",obj],text=True)
    names = sorted(line.split()[-1] for line in symbols.splitlines())
    if names != ["rill_drift","rill_flag"]:
        return dict(error="exports",names=names)
    sp.run(["gcc","-O2",HERE/"oracle.c","signal.o","-o","check"],cwd=folder,check=True)
    output = sp.run(["./check"],cwd=folder,text=True,capture_output=True)
    if output.returncode:
        return dict(error="oracle",code=output.returncode)
    ns, checksum = output.stdout.split()
    return dict(build_ms=elapsed,peak_kib=peak,batch_ms=int(ns)/1e6,checksum=checksum)


def measure():
    results = analyze()
    checksums = set()
    order = []
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        for sid,result in results.items():
            status = trial(folder,sid)
            if "error" in status:
                result.update(status)
                continue
            obj = folder/"signal.o"
            result.update(sha256=digest(obj),object_bytes=obj.stat().st_size,samples=[],
                          disassembly=sp.check_output(["objdump","-d","signal.o"],
                                                     cwd=d,text=True).splitlines())
        valid = [sid for sid,r in results.items() if "error" not in r]
        for i in range(6):
            ids = valid[i//2:]+valid[:i//2]
            if i%2:
                ids.reverse()
            order.append(ids)
            for sid in ids:
                row = trial(folder,sid)
                checksums.add(row["checksum"])
                assert digest(folder/"signal.o")==results[sid]["sha256"]
                results[sid]["samples"].append(row)
    assert len(checksums)==1
    for sid in valid:
        rows = results[sid]["samples"]
        results[sid]["median_mad"] = {key:stats([r[key] for r in rows])
                                     for key in ("build_ms","peak_kib","batch_ms")}
    print(json.dumps(dict(affinity=sorted(os.sched_getaffinity(0)),order=order,
                          results=results),indent=2))


if __name__ == "__main__":
    measure()
