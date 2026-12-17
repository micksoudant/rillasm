"""Interleave builds and verify ELF identity on the same input for each compiler."""
from experiment import reference,build,cases,digest,timing
from pathlib import Path
import tempfile
import random
import time
import json


def measure(d):
    r=timing.setup()
    rng=random.Random(31067)
    for i in [1,2]:
        paths={k:d/k for k in ("base","short")}
        for path in paths.values():
            path.mkdir(exist_ok=True)
        src=reference("short",i)
        samples={k:[] for k in paths}
        order=list(paths)
        binary=None
        for turn in range(16):
            rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns()
                err=build(k,src,paths[k])
                ms=(time.perf_counter_ns()-start)/1e6
                if err:
                    raise ValueError(err)
                data=(paths[k]/"app").read_bytes()
                if binary is not None and data!=binary:
                    raise ValueError("binary drift")
                binary=data
                if turn:
                    samples[k].append(ms)
        b,want=cases(i,"speed")[0]
        run=timing.run_case(d,str(i),b,{k:[v/"app"] for k,v in paths.items()},rounds=31)
        if run["output"]!=digest(want):
            raise ValueError("output")
        r["results"].append(dict(task=i,source=digest(src),binary=digest(binary),build_ms=samples,runtime=run))
    return r


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp)),indent=2))
