"""Recompute paired wall time, kernel call and author aggregates."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import median

here=Path(__file__).resolve().parent
data=json.loads((here/"measurements.json").read_text())


def report(label,series):
    a,b=series
    def describe(values):
        return " ".join(f"{f(values):.3f}" for f in (min,median,max))
    print(label,describe(a),describe(b),f"{median(a)/median(b):.2f}x",sum(x>y for x,y in zip(a,b)))


calls=defaultdict(lambda:[[],[]])
for row in data.pop("calls"):
    size,pair,which,ns=row.split()
    calls[size][int(which)].append(float(ns))
for size,values in calls.items():
    report("ns "+size,values)
for key,d in data.items():
    print(key,"bytes",*d["bytes"])
    for kind in ("runtime","build"):
        report(kind,[[r[0] for r in arm] for arm in d[kind]])
for row in (here/"tokens.txt").read_text().splitlines():
    if "_base" in row:
        enc=row.split()[0]
        continue
    name,*values=row.split()
    if name.startswith("a") and "levels1" in name:
        groups=defaultdict(list)
    groups[name[0]].append(list(map(int,values)))
    if name=="cpower2":
        for arm,records in groups.items():
            print(enc,arm,len(records),*[sum(x) for x in zip(*records)])
for key,d in json.loads((here/"guides.json").read_text()).items():
    for kind in ("runtime","build"):
        report(key+" "+kind,[[r[0] for r in arm] for arm in d[kind]])
