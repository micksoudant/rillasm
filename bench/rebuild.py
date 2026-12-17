"""One-CPU interleaved build and edit measurements with byte and semantic oracles."""
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess as sp
import tempfile
import time
from portfolio import ROOT,setup,sha

def timed(cmd,d,rc=0):
    start=time.perf_counter_ns()
    p=sp.run(cmd,cwd=d,capture_output=True,timeout=90)
    ms=(time.perf_counter_ns()-start)/1e6
    if p.returncode!=rc:
        raise ValueError((cmd,p.returncode,p.stderr[:500]))
    return ms,p.stdout

def summary(samples):
    return {k:dict(median_ms=statistics.median(v),p95_ms=sorted(v)[-2],samples_ms=v) for k,v in samples.items()}

def main():
    report=setup()
    del report["results"],report["linked_text"]
    report.update(rust=sp.check_output(["rustc","-V"],text=True).strip(),
                  go=sp.check_output(["go","version"],text=True).strip(),builds={},
                  method="20 paired repetitions after warmup. Fresh process and output. Alternating order per pair, warm OS files. p95 nearest rank. Project source is rollup. No timing of source writes. Full linked ELF identity checked within each Rill pair.")
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        os.environ.update(GOCACHE=str(d/"go-cache"),GOTELEMETRY="off",GOTOOLCHAIN="local",GOAMD64="v1",GOPROXY="off")
        app=d/"project"
        shutil.copytree(ROOT/"examples/projects/rollup",app)
        caller=app/"main.rill"
        helper=app/"lines.rill"
        orig,dep=caller.read_text(),helper.read_text()
        data=bytes(range(256))*70+b"\n\nx\n"
        cache=d/"cache"
        def build(label,key):
            exe=d/label
            cmd=[ROOT/"rill","build",app,"-o",exe,"--json"]
            if label=="cached": cmd+=["--cache",cache]
            ms,output=timed(cmd,d)
            if json.loads(output)["cache"]!=key: raise ValueError((label,key,output))
            return ms
        build("cached","miss")
        for group in ("unchanged","caller","import"):
            samples={"clean":[],"cached":[]}
            digests=[]
            for i in range(20):
                bias=i+1 if group=="caller" else 0
                needle=i+50 if group=="import" else 10
                caller.write_text(orig.replace("n=0",f"n={bias}"))
                helper.write_text(dep.replace("b,10",f"b,{needle}"))
                for label in list(samples)[::-1 if i%2 else 1]:
                    key="off" if label=="clean" else "hit" if group=="unchanged" else "miss"
                    samples[label].append(build(label,key))
                if (d/"clean").read_bytes()!=(d/"cached").read_bytes(): raise ValueError("binary mismatch")
                if sp.check_output([d/"cached"],input=data)!=f"{bias+data.count(needle)}\n".encode():
                    raise ValueError("wrong count")
                digests.append(sha((d/"cached").read_bytes()))
            report["builds"][group]=dict(times=summary(samples),elf=digests)
        helper.write_text(dep)
        repair={"check_error":[],"test_fixed":[]}
        for i in range(20):
            caller.write_text(orig.replace("add(b)","add(7)"))
            repair["check_error"].append(timed([ROOT/"rill","check",app,"--json"],d,1)[0])
            caller.write_text(orig)
            repair["test_fixed"].append(timed([ROOT/"rill","test",app,"--cache",cache],d)[0])
        report["repair"]=summary(repair)
        commands={"rust":["rustc","-O","-C","linker-features=-lld"],
                  "go":["go","build"],"rill":[ROOT/"rill","build"]}
        files={"rust":ROOT/"bench/lines.rs","go":ROOT/"bench/lines.go","rill":ROOT/"examples/lines.rill"}
        samples={k:[] for k in commands}
        for i in range(21):
            order=list(commands)
            order=order[i%3:]+order[:i%3]
            for label in order:
                src=d/f"lines{i}{files[label].suffix}"
                src.write_text(files[label].read_text()+("\n#" if label=="rill" else "\n//")+str(i)+"\n")
                exe=d/(label+str(i))
                cmd=commands[label]+(["-o",exe,src] if label=="go" else [src,"-o",exe])
                ms,_=timed(cmd,d)
                if sp.check_output([exe],input=data)!=b"73\n": raise ValueError(label)
                if i: samples[label].append(ms)
        report["lines_clean"]=summary(samples)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
