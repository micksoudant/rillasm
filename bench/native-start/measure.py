"""Paired cold-process measurements against frozen git snapshots."""
import json
import os
import platform
import random
import subprocess as sp
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

from bootstrap import HERE, bootstrap
sys.path.insert(0,str(HERE.parent/"speed"))
from check import ALL, BASE, TABLES, build, compare, digest, execute, git

REVISED = "b9347e0e0ac896768fa10873ee5b226d38e007c6"


def measure(folder):
    cpuinfo = Path("/proc/cpuinfo").read_text().split("\n\n")[0]
    cpu = next(s.split(":",1)[1].strip() for s in cpuinfo.splitlines() if s.startswith("model name"))
    flags = next(s.split() for s in cpuinfo.splitlines() if s.startswith("flags"))
    paths = [HERE/name for name in ("bootstrap.py","lookup.s","native.c","measure.py",
                                    "../speed/check.py","../../compiler/stream.s")]
    report = dict(base=BASE,revised=REVISED,cpu=cpu,affinity=sorted(os.sched_getaffinity(0)),
                  python=platform.python_version(),kernel=platform.release(),
                  gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                  linker=sp.check_output(["ld","--version"],text=True).splitlines()[0],
                  sources={p.name:digest(p.read_bytes()) for p in paths},
                  bootstrap_ms={},compiler_bytes={},filters={},order_seed=283,data_seed=217)
    drivers = {}
    for key,rev in [("base",BASE),("revised",REVISED)]:
        path = folder/key
        path.mkdir()
        sp.run(["tar","-xf","-","-C",path],input=git("archive",rev,"rill","compiler"),check=True)
        drivers[key] = path/"rill"
    for key in ["scalar","vbmi"]:
        if key=="vbmi" and not {"avx512f","avx512bw","avx512vbmi"}.issubset(flags):
            continue
        drivers[key] = folder/key
        start = perf_counter_ns()
        bootstrap(drivers[key],key=="vbmi")
        report["bootstrap_ms"][key] = (perf_counter_ns()-start)/1e6
        report["compiler_bytes"][key] = drivers[key].stat().st_size
    rng = random.Random(report["order_seed"])
    data = random.Random(report["data_seed"]).randbytes(8*1024*1024+37)
    report["input"] = digest(data)
    (folder/"input").write_bytes(data)
    for name in ("rot13","posterize"):
        source = folder/(name+".rk")
        source.write_bytes(git("show",BASE+":demos/"+name+".rk"))
        table = TABLES[name]
        outputs = {}

        def check_one(key,i):
            cmd = [drivers[key],"check",source,"--json"]
            start = perf_counter_ns()
            reply = sp.check_output(cmd)
            elapsed = perf_counter_ns()-start
            if json.loads(reply)!={"ok":True,"abi":{"main":"void rill_main(const uint8_t *restrict v_src, uint8_t *restrict v_dst, uint64_t count)"}}:
                raise ValueError(reply)
            return elapsed

        def build_one(key,i):
            dest = folder/f"{name}-{key}-{i}"
            dest.mkdir()
            elapsed = build(drivers[key],dest,[(source,name,table)])
            outputs[key] = dest/name
            return elapsed

        expected = data.translate(table)
        def run_one(key,i):
            return execute(outputs[key],folder/"input",folder/"output",expected)

        report["filters"][name] = dict(source=source.read_text(),check=compare(drivers,15,rng,check_one),
            build=compare(drivers,15,rng,build_one),file_bytes={k:v.stat().st_size for k,v in outputs.items()},
            run=compare(drivers,21,rng,run_one),expected=digest(expected))
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve()),indent=2))
