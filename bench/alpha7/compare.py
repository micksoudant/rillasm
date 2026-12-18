"""Run on Linux x86-64. Pass the alpha 6 rill executable as the only argument."""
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


def build(compiler,src,name):
    sp.run([compiler,"build","-","-o",name],input=src+"\n",text=True,check=True)
    return Path(name).read_bytes()


def run():
    result = {}
    Path("one.ra").write_text('str mesh="'+'abcdef01'*131072+'";\npub first():i32=mesh[0];\n')
    commands = [[r,"app","context","first","one.ra"] for r in (old,new)]
    packet = sp.check_output(commands[0])
    assert b"mesh[0]" in packet and len(packet)<150
    result["query"] = compare(commands,lambda out:out==packet,8)
    repeats = 65536
    Path("data").write_bytes(bytes(range(256))*repeats)
    for name,src,plain,expected in [
        ("high","u64=(x&128)!=0","u64=x>127",128*repeats),
        ("energy","u64=x*x%65536","u64=x*x",sum(x*x for x in range(256))*repeats)
    ]:
        bins = [build(old,src,"a"),build(new,src,"b")]
        assert bins[1]==build(old,plain,"control")
        with open("data","rb") as f:
            samples = compare([["./a"],["./b"]],lambda out:int(out)==expected,12,f)
        result[name] = dict(samples=samples,bytes=list(map(len,bins)),
                            sha256=[hashlib.sha256(b).hexdigest() for b in bins])
    return result


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        print(json.dumps(run(),separators=(",",":")))
