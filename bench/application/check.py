"""Time complete CLI checks on the same game sources. Pass two rill paths."""
import json
import statistics
import subprocess as sp
import sys
import time

base = "demos/last-berth/"
files = [base+"app/"+n+".ra" for n in ("voyage","art","ui","api")]
files.extend(base+n+".rk" for n in ("rules","pigment"))
old, new = sys.argv[1:]
def run(path,mode):
    return sp.check_output([path,"app",*files,"--emit",mode])
if run(old,"c")!=run(new,"c"):
    raise RuntimeError("generated C differs")
rows = [[],[]]
for i in range(12):
    for j in (i%2,1-i%2):
        t = time.perf_counter_ns()
        if run((old,new)[j],"check")!=b"ok\n":
            raise RuntimeError("invalid check output")
        rows[j].append(round((time.perf_counter_ns()-t)/1e6,3))
for row in rows:
    print(min(row),statistics.median(row),max(row))
print(json.dumps(dict(before_ms=rows[0],after_ms=rows[1])))
