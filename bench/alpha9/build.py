"""Measure standalone, uncached native + wasm builds of the two matched radio solutions."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
from verify import SUPPORT

here = Path(__file__).resolve().parent
compilers = [Path(sys.argv[1]).resolve(),here.parents[1]/"rill"]
answers = json.loads((here/"trials.json").read_text())["samples"]
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    (p/"supplied.ra").write_text(SUPPORT["radio"])
    for model in ("1","2"):
        ref = None
        for pair in range(8):
            for i in ((0,1) if pair%2==0 else (1,0)):
                name = "ae"[i]+"radio"+model
                (p/"solution.ra").write_text(answers[name][-1]["source"])
                out = [p/"n.o",p/"w.o"]
                for f in out:
                    f.unlink(missing_ok=True)
                start = time.perf_counter_ns()
                sp.run([compilers[i],"app","supplied.ra","solution.ra","--emit","obj","-o","n.o",
                        "--also-wasm","w.o"],cwd=d,check=True)
                elapsed = (time.perf_counter_ns()-start)/1e6
                data = [f.read_bytes() for f in out]
                if ref is None:
                    ref = data
                assert data==ref
                print(name,round(elapsed,4),flush=True)
