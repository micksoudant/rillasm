"""Profile v2.0.0 clean and edit paths from the matched study. Linux only."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
MATCHED = HERE.parent/"matched21"
ROOT = HERE.parents[1]
PIN = "9c8048e15d1af2e76d3ac4cb506dab647fba0b2c"
NAMES = ["bill","credits"]


def fresh(folder):
    folder.mkdir()
    with sp.Popen(["git","archive",PIN,"rill","compiler"],cwd=ROOT,stdout=sp.PIPE) as archive:
        sp.run(["tar","-xC",folder],stdin=archive.stdout,check=True)
    assert archive.returncode==0
    return folder/"rill"


def timed(folder, cmd, payload=None):
    start = perf_counter_ns()
    result = sp.run(cmd,cwd=folder,check=True,input=payload,capture_output=True,text=True)
    return (perf_counter_ns()-start)/1e6, result.stdout


def object_args(name):
    return ["obj",name+".rk","--target","x86-64","-o",name+".o"]


def trace(folder, rill, name):
    cmd = ["python3","-ISB","--check-hash-based-pycs","always",HERE/"trace.py",
           rill.parent/"compiler",*object_args(name)]
    elapsed, text = timed(folder,cmd)
    row = {key:int(value)/1e6 for key,value in (line.split() for line in text.splitlines())}
    row["remaining"] = elapsed-sum(row.values())
    row["total"] = elapsed
    return row


def verify(folder, stage, expected):
    actual = [hashlib.sha256((folder/(name+".o")).read_bytes()).hexdigest() for name in NAMES]
    assert actual==expected
    sp.run(["gcc","-O2",MATCHED/"frozen/oracle.c","bill.o","credits.o","-o","check"],
           cwd=folder,check=True)
    timed(folder,["./check",str(stage)])


def measure(folder, rill, project, mode):
    row = {}
    for stage, names in [(3,NAMES),(4,["credits"])]:
        sources, hashes = project[stage]
        for name in names:
            (folder/(name+".rk")).write_text(sources[name])
            (folder/(name+".o")).unlink(missing_ok=True)
        if mode=="trace":
            for name in names:
                for key,value in trace(folder,rill,name).items():
                    row[f"{stage}_{name}_{key}"] = value
        elif mode=="batch":
            payload = "".join(json.dumps(object_args(name))+"\n" for name in names)
            elapsed, reply = timed(folder,[rill,"batch"],payload)
            assert [json.loads(line)["ok"] for line in reply.splitlines()]==[True]*len(names)
            row[str(stage)] = elapsed
        else:
            row[str(stage)] = sum(timed(folder,[rill,*object_args(n)])[0] for n in names)
        verify(folder,stage,hashes)
    return row


def report():
    results = dict(pin=PIN, affinity=sorted(os.sched_getaffinity(0)), python=platform.python_version(),
                   gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                   cpu=next(s for s in Path("/proc/cpuinfo").read_text().splitlines()
                            if s.startswith("model name")), orders=[], samples={})
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        tools = {key:fresh(folder/key) for key in ("fresh","prepared")}
        results["prepare_ms"] = timed(folder,[tools["prepared"],"prepare"])[0]
        os.environ["RILL"]=str(tools["fresh"])
        sys.path.insert(0,str(MATCHED))
        from replay import drafts, load
        from measure import stats
        metadata = load(MATCHED/"native.json")["results"]
        projects = {}
        for sid in (7,8):
            projects[sid] = {}
            for event,sources,_ in drafts(sid):
                stage = event["stage"]
                hashes = []
                for name in NAMES:
                    (folder/(name+".rk")).write_text(sources[name])
                    timed(folder,[tools["fresh"],*object_args(name)])
                    hashes.append(hashlib.sha256((folder/(name+".o")).read_bytes()).hexdigest())
                if stage==4:
                    assert hashes==metadata[str(sid)]["sha256"]
                verify(folder,stage,hashes)
                projects[sid][stage] = sources, hashes
        cells = [(s,k,m) for s in projects for k in tools for m in ("single","batch","trace")]
        for i in range(-1,8):
            pivot = (i//2)*3
            order = cells[pivot:]+cells[:pivot]
            if i%2:
                order.reverse()
            results["orders"].append(order)
            for sid, key, mode in order:
                row = measure(folder,tools[key],projects[sid],mode)
                if i>=0:
                    results["samples"].setdefault(f"{sid}_{key}_{mode}",[]).append(row)
        results["median_mad"] = {name:{k:stats([r[k] for r in rows]) for k in rows[0]}
                                 for name,rows in results["samples"].items()}
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    report()
