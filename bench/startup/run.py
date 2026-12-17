"""Pair clean builds of the same submitted sources and compare entire executables."""
from pathlib import Path
import json
import random
from statistics import median
import subprocess as sp
import sys
import tempfile
import time

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
sys.path.insert(0,str(here.parent/"ten"))
from portfolio import setup,sha
from study import compile_app,cases,repo
from spec import files

def measure(tmp,before):
    result=setup()
    answers=json.loads((here.parent/"ten/answers.json").read_text())
    result.update(control="16b0eba",rust=sp.check_output(["rustc","-V"],text=True).strip(),
                  go=sp.check_output(["go","version"],text=True).strip(),
                  method="Fresh CLI including source staging, warm dependencies. Shuffle build order per task. Check every executable against the large oracle outside timing. First round excluded.")
    rng=random.Random(4923)
    for i in range(1,11):
        sources={}
        for row in answers:
            m=row["mode"]
            if m not in ("plain","go","rust"): continue
            s=row["tasks"][str(i)][-1]["source"]
            sources[m+row["id"][0]]=s
            if m=="plain": sources["before"+row["id"][0]]=s
        keys=list(sources)
        builds={k:[] for k in keys}
        binaries={}
        (data,expected),=cases(i,"speed")
        for turn in range(5):
            rng.shuffle(keys)
            for k in keys:
                d=tmp/f"{i}-{turn}-{k}"
                d.mkdir()
                start=time.perf_counter_ns()
                if k.startswith("before"):
                    for path,src in files("plain",i,sources[k]).items(): (d/path).write_text(src)
                    exe=d/"app"
                    sp.run([before/"rill","build","main.rill","--target","x86-64","-o",exe],cwd=d,check=True)
                else:
                    exe=compile_app(k[:-1],i,sources[k],d)
                ms=(time.perf_counter_ns()-start)/1e6
                if turn: builds[k].append(ms)
                if sp.check_output([exe],input=data,timeout=10)!=expected: raise ValueError((k,i))
                if k.startswith(("before","plain")):
                    digest=sha(exe.read_bytes())
                    if binaries.setdefault(k[-1],digest)!=digest: raise ValueError(("changed ELF",i,k))
        summary={m:median(median(builds[m+j]) for j in "123") for m in ("before","plain","rust","go")}
        print(i,summary,file=sys.stderr,flush=True)
        result["results"].append(dict(task=i,input=sha(data),output=sha(expected),elf=binaries,
            sources={k:sha(s.encode()) for k,s in sources.items()},samples_ms=builds,
            median_ms={k:median(v) for k,v in builds.items()},by_mode=summary))
    return result

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp),Path(sys.argv[1]).resolve()),indent=2))
