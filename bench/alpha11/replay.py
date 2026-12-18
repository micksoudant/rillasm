"""Recheck every submitted unit and alternate fresh builds and native calls on identical inputs."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
from verify import check

here=Path(__file__).resolve().parent
rill=Path(sys.argv[1]).resolve()
trials=json.loads((here/"trials.json").read_text())
assert trials["guides"]["e"]==(here.parents[1]/"skills/rillasm/NATIVE.md").read_text()
answers=trials["samples"]


def run(*cmd):
    return sp.check_output(cmd,cwd=p,text=True,timeout=30)


with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for key,drafts in answers.items():
        src=drafts[-1]["source"]
        for flags in ((),("--dev",)):
            result=check(rill,key[1:-1],src,flags)
            if result!="PASS":
                raise SystemExit((key,flags,result))
    for task in ("product","energy","queue","span","flags"):
        if len(sys.argv)>2:
            arms="ade" if task=="flags" else "ae"
        elif task=="flags":
            continue
        else:
            arms="abd" if task=="span" else "abcd"
        ref=None
        for model in "12":
            for pair in range(6):
                for arm in (arms if pair%2==0 else arms[::-1]):
                    key=arm+task+model
                    (p/"answer.ra").write_text(answers[key][-1]["source"])
                    start=time.perf_counter_ns()
                    run(rill,"app","answer.ra","--emit","obj","-o","unit.o")
                    elapsed=(time.perf_counter_ns()-start)/1e6
                    obj=(p/"unit.o").read_bytes()
                    if pair==0:
                        run("gcc","-O2","-D"+task.upper(),here/"native.c","unit.o","-o",key)
                    checksum,ns=run("./"+key).split()
                    if ref is None:
                        ref=checksum
                    assert checksum==ref,(key,checksum,ref)
                    print(key,pair,len(obj),hashlib.sha256(obj).hexdigest()[:16],
                          round(elapsed,4),int(ns)/1e6,checksum,flush=True)
