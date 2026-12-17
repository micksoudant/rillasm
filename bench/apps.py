"""Reproduce the 0.2 application benchmarks. Requires GNU base64 and SDL3."""
import base64
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess as sp
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
RILL = ROOT / "rill"
GNU = "/usr/bin/base64"


def command(*args, **kw):
    return sp.run(args, check=True, **kw)


def summary(samples):
    ordered = sorted(samples)
    return dict(median=statistics.median(samples), minimum=min(samples), maximum=max(samples),
                p95=ordered[(95*len(samples)-1)//100], p99=ordered[(99*len(samples)-1)//100])


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def measure_codec(d):
    programs = {"gnu": GNU}
    for target in ["portable", "dispatch"]:
        programs[target] = d/target
        command(RILL, "build", ROOT/"apps/base64.rill", "--target", target, "-o", programs[target])
    fixture = d/"data"
    source = random.Random(7051).randbytes((32 << 20) + 1)
    fixture.write_bytes(source)
    raw, wrapped = d/"raw", d/"wrapped"
    raw.write_bytes(base64.b64encode(source))
    wrapped.write_bytes(base64.encodebytes(source))
    del source
    jobs = [("encode plain", ["-w0"], fixture, raw), ("encode wrapped", [], fixture, wrapped),
            ("decode plain", ["-d"], raw, fixture), ("decode wrapped", ["-d"], wrapped, fixture)]
    results = []
    rng = random.Random(143)
    for name,args,src,ref in jobs:
        gold = digest(ref)
        dest = d/"output"
        for sink in ("discard", "file"):
            samples = {k: [] for k in programs}
            def run(key, path):
                with path.open("wb") as out:
                    t = time.perf_counter_ns()
                    command(programs[key], *args, src, stdout=out)
                    return (time.perf_counter_ns()-t)/1e6
            path = dest if sink=="file" else Path(os.devnull)
            for key in programs:
                run(key,dest)
                if digest(dest) != gold:
                    raise RuntimeError(f"Incorrect output from {key} on {name}")
                run(key,path)
            order = list(programs)
            for _ in range(9):
                rng.shuffle(order)
                for k in order:
                    samples[k].append(run(k,path))
            stats = {k: summary(v) for k,v in samples.items()}
            results.append(dict(task=name, sink=sink, input_bytes=src.stat().st_size,
                                output_bytes=ref.stat().st_size, sha256=gold, ms=stats, raw_ms=samples,
                                speedup=stats["gnu"]["median"]/stats["dispatch"]["median"]))
    return results


def game(d):
    exe = d/"skylark"
    command(RILL, "build", ROOT/"apps/skylark.rill", "-o", exe)
    command(exe,"--test",env={**os.environ,"SDL_VIDEODRIVER":"dummy"},timeout=15)
    data = list(map(int,sp.check_output([exe,"--bench"]).split()))
    h = hashlib.sha256()
    with sp.Popen([exe,"--video"], stdout=sp.PIPE) as p:
        for chunk in iter(lambda:p.stdout.read(1<<20),b""):
            h.update(chunk)
        if p.wait():
            raise RuntimeError("video failed")
    return dict(sha256=h.hexdigest(),frames=len(data),raw_ns=data,ns=summary(data))


if __name__=="__main__":
    allowed=sorted(os.sched_getaffinity(0))
    cpu=allowed[min(2,len(allowed)-1)]
    os.sched_setaffinity(0,{cpu})
    model=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name"))
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        report=dict(cpu=model,logical_cpu=cpu,gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                    original=sp.check_output([GNU,"--version"],text=True).splitlines()[0],
                    filesystem=os.statvfs(tmp).f_bsize, codec=measure_codec(d),game=game(d))
        print(json.dumps(report,indent=2))
