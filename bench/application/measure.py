"""Alternate the two Linux game builds. Run from a checkout on an idle host."""
import json
from pathlib import Path
import re
import statistics
import subprocess as sp
import tempfile
import time

if not __debug__:
    raise SystemExit("Run without -O to keep all parity checks active.")

root = Path(__file__).resolve().parents[2]
game = root / "demos/last-berth"
modes = ["inline","app"]
results = {name: [] for name in modes}
out = root / "bin/last-berth"
exe = out / "berth"

def run(*args):
    return sp.check_output(args,cwd=root,text=True)

with tempfile.TemporaryDirectory() as temp:
    tmp = Path(temp)
    for i in range(6):
        for mode in modes[::-1] if i%2 else modes:
            start = time.perf_counter_ns()
            run(game/"build","linux",mode)
            elapsed = (time.perf_counter_ns()-start)/1e6
            lines = run(exe,"--bench").splitlines()
            assert [s.split()[-1] for s in lines[:2]] == ["31557651","2763998053"]
            timing = [float(re.search(r"(\d+\.\d+) ms",s)[1]) for s in lines]
            size = int(run("size",exe).splitlines()[1].split()[0])
            results[mode].append([round(elapsed,3),*timing,size])
            if i==0:
                log = run(game/"native-test")
                if mode=="inline":
                    control = log
                assert log==control
                for item in log.splitlines():
                    if "  " not in item:
                        continue
                    png = item.split("  ")[0]+".png"
                    if (out/png).exists():
                        data = (out/png).read_bytes()
                        if mode=="inline":
                            (tmp/png).write_bytes(data)
                        assert data==(tmp/png).read_bytes(),png
                if mode=="app":
                    assert len(list(tmp.glob("*.png")))==16
                print(mode, "native scenarios passed",flush=True)
for mode in modes:
    print(mode,[(min(col),statistics.median(col),max(col)) for col in zip(*results[mode])])
print(json.dumps(results))
