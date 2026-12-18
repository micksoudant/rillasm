from collections import defaultdict
from pathlib import Path
from statistics import median

here=Path(__file__).resolve().parent


def stats(xs):
    return " ".join(f"{f(xs):.3f}" for f in (median,min,max))


times=defaultdict(list)
for row in (here/"build.txt").read_text().splitlines()[1:]:
    workload,trial,stage,ms=row.split()
    times[workload+" "+stage].append(float(ms))
for key,samples in times.items():
    print(key,stats(samples))
totals=defaultdict(list)
for row in (here/"tokens.txt").read_text().splitlines():
    if "_base" in row:
        enc=row.split()[0]
        continue
    name,*values=row.split()
    totals[enc+name[0]].append(tuple(map(int,values)))
for key,records in totals.items():
    print(key,len(records),*[sum(x) for x in zip(*records)])
native=defaultdict(list)
for row in (here/"replay.txt").read_text().splitlines():
    name,pair,size,digest,build,execute,checksum=row.split()
    native[name].append((int(size),digest,float(build),float(execute)))
for name,rows in sorted(native.items()):
    size,digest,build,execute=zip(*rows)
    assert len(set(digest))==1
    print(name,size[0],digest[0],stats(build),stats(execute))
cli=defaultdict(lambda:[[],[]])
for row in (here/"query/timing.txt").read_text().splitlines():
    mode,cmd,pair,i,elapsed,digest=row.split()
    cli[mode+" "+cmd][int(i)].append(float(elapsed))
for key,(a,b) in cli.items():
    print(key,stats(a),stats(b),round(100*(1-median(b)/median(a)),1),sum(x>y for x,y in zip(a,b)))
final=defaultdict(list)
for row in (here/"final.txt").read_text().splitlines():
    name,pair,size,digest,build,execute,checksum=row.split()
    final[name].append((int(size),digest,float(build),float(execute)))
for name in sorted(final):
    if name.startswith("a"):
        a=final[name]
        e=final["e"+name[1:]]
        print(name[1:],a[0][0],e[0][0],"same" if a[0][1]==e[0][1] else "changed")
        for idx in (2,3):
            print(stats([r[idx] for r in a]),stats([r[idx] for r in e]),
                  sum(x[idx]>y[idx] for x,y in zip(a,e)))
