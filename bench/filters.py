"""Fresh native builds and process runs on warm file-backed streams."""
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

ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    "rot13":bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                            b"NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm"),
    "posterize":bytes([0]*64+[85]*64+[170]*64+[255]*64),
}


def sample(cmd, **kwargs):
    start = perf_counter_ns()
    sp.run(cmd, check=True, **kwargs)
    return (perf_counter_ns()-start)/1e6


def stats(xs):
    mid = median(xs)
    return dict(median_ms=mid,mad_ms=median([abs(x-mid) for x in xs]),samples_ms=xs)


def main():
    data = random.Random(217).randbytes(8*1024*1024+37)
    report = dict(bytes=len(data),input=sha256(data).hexdigest(),
                  affinity=sorted(os.sched_getaffinity(0)),architecture=platform.machine(),
                  gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                  compiler=sp.check_output([ROOT/"rill","--version"],text=True).strip(),filters={})
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d/"data").write_bytes(data)
        for name,table in TABLES.items():
            src = ROOT/"demos"/(name+".rk")
            expected = data.translate(table)
            builds,runs = [],[]
            for i in range(12):
                exe = d/f"app{i}"
                build = sample([ROOT/"rill","build",src,"-o",exe])
                with open(d/"data","rb") as f, open(d/"result","wb") as out:
                    run = sample([exe],stdin=f,stdout=out)
                if (d/"result").read_bytes()!=expected:
                    raise ValueError((name,i))
                if i:
                    builds.append(build)
                    runs.append(run)
            report["filters"][name] = dict(source=sha256(src.read_bytes()).hexdigest(),
                    expected=sha256(expected).hexdigest(),build=stats(builds),run=stats(runs))
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
