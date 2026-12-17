"""Fresh checkout vs the first 2.0 compiler, including startup and all changed builds."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
from statistics import median
import subprocess as sp
import tempfile
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
BASE = "a0cc8f6b201e63157d56f5b9a2c3ac3601490b81"
ALL = bytes(range(256))
TABLES = {
    "rot13": bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                             b"NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm"),
    "posterize": bytes(level for level in (0, 85, 170, 255) for _ in range(64)),
    "identity": ALL,
}
SIZES = (0, 4096, 8*1024*1024+37)


def digest(data):
    return sha256(data).hexdigest()


def git(*args):
    return sp.check_output(["git", *args], cwd=ROOT)


def stats(times):
    mid = median(times)
    return dict(median_ms=mid, mad_ms=round(median(abs(t-mid) for t in times), 6),
                samples_ms=times)


def compare(names, count, rng, measure):
    # Round zero warms the file cache and is checked but excluded from timings.
    samples = {key: [] for key in names}
    for i in range(count+1):
        order = list(names)
        rng.shuffle(order)
        for key in order:
            ns = measure(key, i)
            if i:
                samples[key].append(ns/1e6)
    return {key: stats(times) for key,times in samples.items()}


def build(driver, folder, jobs, batch=False):
    commands = [["build", str(src), "-o", str(folder/name)] for src,name,_ in jobs]
    if batch:
        start = perf_counter_ns()
        payload = "".join(json.dumps(cmd)+"\n" for cmd in commands)
        replies = sp.check_output([driver, "batch"], input=payload, text=True).splitlines()
        elapsed = perf_counter_ns()-start
        if len(replies)!=len(jobs) or not all(json.loads(r).get("ok") is True for r in replies):
            raise ValueError(replies)
    else:
        start = perf_counter_ns()
        for cmd in commands:
            sp.run([driver,*cmd],check=True)
        elapsed = perf_counter_ns()-start
    # Every executable, including warmups and intermediate edits, must work.
    for _,name,table in jobs:
        if sp.check_output([folder/name],input=ALL)!=table:
            raise ValueError((driver,name,"all bytes"))
    return elapsed


def execute(exe, src, dest, expected):
    with open(src,"rb") as f, open(dest,"wb") as out:
        start = perf_counter_ns()
        sp.run([exe],stdin=f,stdout=out,check=True)
        elapsed = perf_counter_ns()-start
    if dest.read_bytes()!=expected:
        raise ValueError((exe,len(expected)))
    return elapsed


def benchmark(d):
    ref = d/"base"
    ref.mkdir()
    sp.run(["tar","-xf","-","-C",ref],input=git("archive",BASE,"rill","compiler"),check=True)
    drivers = {"base":ref/"rill", "new":ROOT/"rill"}
    paths = [ROOT/"rill",*sorted((ROOT/"compiler").glob("*"))]
    files = {str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths if p.is_file()}
    cpu = next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
               if s.startswith("model name"))
    report = dict(base=BASE, candidate=files, script=digest(Path(__file__).read_bytes()),
                  cpu=cpu, affinity=sorted(os.sched_getaffinity(0)), python=platform.python_version(),
                  gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                  linker=sp.check_output(["ld","--version"],text=True).splitlines()[0],
                  order_seed=720, data_seed=217, filters={})
    rng = random.Random(report["order_seed"])
    data = random.Random(report["data_seed"]).randbytes(max(SIZES))
    report["input"] = digest(data)
    for n in SIZES:
        (d/f"data{n}").write_bytes(data[:n])
    edits = []
    for name,table in TABLES.items():
        src = d/(name+".rk")
        source = (git("show",BASE+":demos/"+name+".rk") if name!="identity"
                  else b"main(src,!dst):u8:=src\n")
        src.write_bytes(source)
        if name!="identity":
            decl,expr = source.decode().strip().split(":=")
            for mask in range(1,9):
                stem = name+str(mask)
                edited = d/(stem+".rk")
                edited.write_text(f"{decl}:=({expr})^{mask}\n")
                edits.append((edited,stem,bytes(v^mask for v in table)))
        runs, sizes, programs = {}, {}, {}

        def one(key,i):
            output = d/f"{name}-{key}-{i}"
            output.mkdir()
            ns = build(drivers[key],output,[(src,name,table)])
            programs[key] = output/name
            size = programs[key].stat().st_size
            if sizes.setdefault(key,size)!=size:
                raise ValueError("unstable executable size")
            return ns

        single = compare(drivers,9,rng,one)
        for n in SIZES:
            expected = data[:n].translate(table)
            def run(key,i):
                return execute(programs[key],d/f"data{n}",d/"output",expected)
            runs[str(n)] = dict(expected=digest(expected),timings=compare(drivers,17,rng,run))
        report["filters"][name] = dict(source=digest(source),build=single,
                                       file_bytes=sizes,runs=runs)

    def series(key,i):
        output = d/f"edits-{key}-{i}"
        output.mkdir()
        return build(drivers["new" if key=="batch" else key],output,edits,key=="batch")

    report["edits"] = dict(count=len(edits),
        sources={name:digest(src.read_bytes()) for src,name,_ in edits},
        total=compare(["base","new","batch"],5,rng,series))
    if files != {str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths if p.is_file()}:
        raise ValueError("compiler changed during benchmark")
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(benchmark(Path(tmp).resolve()),indent=2))
