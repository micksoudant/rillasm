"""Fresh Linux x86-64 launches and batches. Run from a checkout with the baseline."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import shutil
from statistics import median
import subprocess as sp
import tempfile
from time import perf_counter_ns

ROOT=Path(__file__).resolve().parents[2]
BASE="8b00b076d0808e20e579476e3b714f755b3a3c71"
NAMES=("base","staged","launcher","prepared","checkout","ready")
SEED=612
DATA=bytes(range(256))*257
ASCII=b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
ROT=bytes.maketrans(ASCII,b"NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm")
EXPECTED=DATA.translate(ROT)


def digest(s):
    return sha256(s).hexdigest()


def stats(ns):
    ms=[x/1e6 for x in ns]
    m=median(ms)
    return dict(median_ms=m,mad_ms=median(abs(x-m) for x in ms),samples_ms=ms)


def stage(folder):
    archive=sp.check_output(["git","archive",BASE,"rill","compiler","demos"],cwd=ROOT)
    files=[ROOT/"rill",*sorted((ROOT/"compiler").glob("*"))]
    sources={str(p.relative_to(ROOT)):p.read_bytes() for p in files if p.is_file()}
    for name in NAMES:
        p=folder/name
        p.mkdir()
        sp.run(["tar","-xf","-","-C",p],input=archive,check=True)
        if name in ("checkout","ready"):
            for path,data in sources.items():
                (p/path).write_bytes(data)
        elif name!="base":
            # Pin the pre-object-emission executable() implementation.
            # Exclude changes in parsing, editing and native backends.
            cli=p/"compiler/cli.py"
            old=cli.read_text()
            new=sp.check_output(["git","show","ac549d5:compiler/cli.py"],cwd=ROOT,text=True)
            def body(text):
                return text[text.index("def executable("):text.index("def source(")]
            cli.write_text(old.replace(body(old),body(new)))
            if name!="staged":
                (p/"rill").write_bytes(sources["rill"])
    return {path:digest(data) for path,data in sources.items()}


def timed(p,cmd,data=None):
    start=perf_counter_ns()
    result=sp.check_output(["./rill",*cmd],cwd=p,input=data)
    return perf_counter_ns()-start,result


def driver(folder):
    hashes=stage(folder)
    report=dict(baseline=BASE,order_seed=SEED,python=platform.python_version(),
                cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name")),
                affinity=sorted(os.sched_getaffinity(0)),sources=hashes,
                ld=sp.check_output(["ld","--version"],text=True).splitlines()[0],
                prepare={},work={})
    rng=random.Random(SEED)
    for name in ("prepared","ready"):
        p=folder/name
        samples=[]
        for _ in range(9):
            cache=p/"compiler/__pycache__"
            if cache.exists():
                shutil.rmtree(cache)
            samples.append(timed(p,["prepare"])[0])
        report["prepare"][name]=dict(**stats(samples),
            bytes=sum(f.stat().st_size for f in cache.glob("*.pyc")))
    for name in NAMES:
        p=folder/name
        for i in range(32):
            (p/f"test{i}.rk").write_text(f"f{i} xk=x*k+{i}\n")
        for i in range(8):
            (p/f"app{i}.rk").write_text(f":=x^{i+1}\n")
    check_jobs=[["check",f"test{i}.rk"] for i in range(32)]
    build_jobs=[["build",f"app{i}.rk","-o",f"app{i}"] for i in range(8)]
    replies=lambda jobs: b'{"ok": true}\n'*len(jobs)
    requests=lambda jobs: "".join(json.dumps(job)+"\n" for job in jobs).encode()
    runs={
        "check":(["check","demos/rot13.rk"],None,b"ok\n"),
        "check32":(["batch"],requests(check_jobs),replies(check_jobs)),
        "build":(["build","demos/rot13.rk","-o","rot"],None,b""),
        "build8":(["batch"],requests(build_jobs),replies(build_jobs)),
        "run":(["run","demos/rot13.rk"],DATA,EXPECTED),
    }
    hashes={}
    for task,(cmd,data,expected) in runs.items():
        rows={name:[] for name in NAMES}
        for i in range(16):
            order=list(NAMES)
            rng.shuffle(order)
            for name in order:
                p=folder/name
                apps={"rot":EXPECTED} if task=="build" else (
                    {f"app{j}":bytes(x^(j+1) for x in DATA) for j in range(8)}
                    if task=="build8" else {})
                for file in apps:
                    (p/file).unlink(missing_ok=True)
                ns,result=timed(p,cmd,data)
                if result!=expected:
                    raise ValueError((name,task,result[:100]))
                if i:
                    rows[name].append(ns)
                for file,out in apps.items():
                    exe=p/file
                    h=digest(exe.read_bytes())
                    if hashes.setdefault(file,h)!=h or sp.check_output([exe],input=DATA)!=out:
                        raise ValueError((name,file))
        report["work"][task]={name:stats(samples) for name,samples in rows.items()}
    report["programs"]=hashes
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(driver(Path(tmp).resolve()),indent=2))
