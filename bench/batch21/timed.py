"""Child process for one successful series. Save object snapshots for verification."""
import sys
from time import perf_counter_ns as clock
import draft

marks = []
data = []

def changes():
    for name,value in (("x",3),("y",5),("x",7),("x",9),("y",2)):
        src = name+".rk"
        dst = name+".o"
        with open(src,"w") as stream:
            stream.write(f"rise(x):u16->u64=x*{value}\n")
        start = clock()
        yield src,dst
        marks.append((clock()-start)/1e6)
        with open(dst,"rb") as stream:
            data.append(stream.read())


if sys.argv[1]=="primary":
    assert draft.build(changes())==[True]*5
else:
    assert draft.rebuild(changes())==[None]*5
for index,blob in enumerate(data):
    with open(f"step{index}.o","wb") as stream:
        stream.write(blob)
print(*marks)
