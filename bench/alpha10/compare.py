"""Run on Linux x86-64. Pass the alpha 9 rill executable as the only argument."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

old = Path(sys.argv[1]).resolve()
new = Path(__file__).resolve().parents[2]/"rill"


def measure(args,stdin=None):
    start = time.perf_counter_ns()
    with sp.Popen(args,stdin=stdin,stdout=sp.PIPE) as p:
        output = p.stdout.read()
        _,status,usage = os.wait4(p.pid,0)
        p.returncode = os.waitstatus_to_exitcode(status)
        elapsed = (time.perf_counter_ns()-start)/1e6
        if p.returncode:
            raise sp.CalledProcessError(p.returncode,args)
    return output,[round(elapsed,4),round(1000*(usage.ru_utime+usage.ru_stime),4),usage.ru_maxrss]


def compare(args,check,pairs,data=None):
    samples = [[],[]]
    for i in range(pairs):
        for k in ((0,1) if i%2==0 else (1,0)):
            if data:
                data.seek(0)
            output,stats = measure(args[k],data)
            assert check(output),output[:100]
            samples[k].append(stats)
    return samples


HERE = Path(__file__).resolve().parent
TASKS = {
    "mask":("(x>37)*(x-37)+(x<37)*(37-x)",lambda x:abs(x-37)),
    "select":("x>37?x-37:37-x",lambda x:abs(x-37)),
    "extrema":("max(x,37)-min(x,37)",lambda x:abs(x-37)),
    "control":("x>127",lambda x:int(x>127)),
    "fallback":("x>187?x*x:0",lambda x:x*x if x>187 else 0)
}


def run():
    result={}
    repeats=65536
    Path("data").write_bytes(bytes(range(256))*repeats)
    for name,(expr,oracle) in TASKS.items():
        Path("test.rk").write_text("u64="+expr+"\n")
        expected=sum(map(oracle,range(256)))*repeats
        args=[[tool,"build","test.rk","-o",out] for tool,out in ((old,"before"),(new,"after"))]
        for cmd in args:
            sp.run(cmd,check=True)
            with open("data","rb") as f:
                assert int(sp.check_output(["./"+cmd[-1]],stdin=f))==expected
        builds=compare(args,lambda out:out==b"",8)
        bins=[Path(n).read_bytes() for n in ("before","after")]
        with open("data","rb") as f:
            runtime=compare([["./before"],["./after"]],lambda out:int(out)==expected,12,f)
        if name in ("control","fallback"):
            assert bins[0]==bins[1]
        if name=="mask":
            for tool,symbol in ((old,"before"),(new,"after")):
                sp.run([tool,"obj","test.rk","-o","sum.o"],check=True)
                sp.run(["objcopy","--redefine-sym","rill_main="+symbol,"sum.o",symbol+".o"],check=True)
            sp.run(["gcc","-O2",HERE/"kernel.c","before.o","after.o","-o","time"],check=True)
            result["calls"]=sp.check_output(["./time"],text=True).splitlines()
        result[name]=dict(source=expr,build=builds,runtime=runtime,bytes=list(map(len,bins)),
                          sha256=[hashlib.sha256(b).hexdigest() for b in bins])
    return result


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        print(json.dumps(run(),indent=1))
