"""Profile build cost, startup and frame times. Each process renders all 1,200 frames."""
from pathlib import Path
import hashlib
import json
import os
import random
import shutil
import statistics as st
import subprocess as sp
import sys
import tempfile
import time

here=Path(__file__).resolve().parent
repo=here.parents[1]
sys.path.insert(0,str(repo/"bench"))
from portfolio import setup, text_bytes, sha

SNAP="8d4b34557bcf542c493ce622a9292dd6fd8ecbf3ceeebe645060c796b79cd479"
VIDEO="afde50d4ff04b858fdb97b03d64177b74f11a364e545a4a1487811f5353dfc3d"


def stages():
    src=(repo/"apps/skylark.rill").read_text()
    # Only expand checked row fills. Keep all other changes in the loop control.
    loop=src.replace("    fill32(f,u64(y)*W+u64(x),u64(w),c,W,u64(h))",
                     "    for r in range(u64(h)):fill32(f,(u64(y)+r)*W+u64(x),u64(w),c)")
    loop=loop.replace("                fill32(f,u64(prev)*W+i,1,4290731390 if k==0 else 4285675630,W,u64(edge-prev))",
                      "                for r in range(u64(edge-prev)):fill32(f,(u64(prev)+r)*W+i,1,4290731390 if k==0 else 4285675630)")
    loop=loop.replace("            fill32(f,u64(edge)*W+i,1,col,W,u64(bottom[i]-edge))",
                      "            for r in range(u64(bottom[i]-edge)):fill32(f,(u64(edge)+r)*W+i,1,col)")
    if loop.count("for r in range(u64(")!=3:
        raise ValueError("loop control drift")
    return dict(old=(here/"baseline.rill").read_text(),loop=loop,current=src)


def stats(v):
    m=st.median(v)
    return dict(median=m,mad=st.median(abs(x-m) for x in v),samples=v)


def launch(cmd):
    t=time.perf_counter_ns()
    output=sp.check_output(cmd,timeout=20)
    return (time.perf_counter_ns()-t)/1e6,output


def measure(d, initial=False):
    info=setup()
    del info["results"],info["method"]
    info["sdl"]=sp.check_output(["pkg-config","--modversion","sdl3"],text=True).strip()
    src=stages()
    info["sources"]={k:sha(s.encode()) for k,s in src.items()}
    old=d/"base"
    old.mkdir()
    data=sp.check_output(["git","archive","643bb2f","skills/rillasm","rill","apps/skylark.rill"],cwd=repo)
    sp.run(["tar","-xf","-","-C",old],input=data,check=True)
    if (old/"apps/skylark.rill").read_text()!=src["old"]:
        raise ValueError("baseline changed")
    compiler_root=repo
    if initial:
        compiler_root=d/"initial"
        shutil.copytree(repo/"skills/rillasm",compiler_root/"skills/rillasm")
        shutil.copy2(repo/"rill",compiler_root/"rill")
        shutil.copy2(here/"inline.h",compiler_root/"skills/rillasm/scripts/raster.h")
    for key,s in src.items(): (d/(key+".rill")).write_text(s)
    order=list(src)
    rng=random.Random(4341)
    build={k:[] for k in src}
    app={}
    for i in range(8):
        rng.shuffle(order)
        for k in order:
            compiler=(old if k=="old" else compiler_root)/"rill"
            app[k]=d/(k+str(i))
            ms,_=launch([compiler,"build",d/(k+".rill"),"--target","x86-64","-o",app[k]])
            if i: build[k].append(ms)
    info["build_ms"]={k:stats(vals) for k,vals in build.items()}
    info["snapshot_sha256"]=SNAP
    info["video_sha256"]=VIDEO
    info["peak_rss_kib"]={}
    sp.run(["gcc","-O2",here.parent/"jpeg/rss.c","-o",d/"rss"],check=True)
    for k,exe in app.items():
        info["linked_text"][k]=text_bytes(exe)
        sp.run([exe,"--test"],env={**os.environ,"SDL_VIDEODRIVER":"dummy"},check=True,timeout=20)
        digest=hashlib.sha256()
        with sp.Popen([exe,"--video"],stdout=sp.PIPE) as p:
            for chunk in iter(lambda:p.stdout.read(1024**2),b""): digest.update(chunk)
            if p.wait() or digest.hexdigest()!=VIDEO:
                raise ValueError((k,"replay drift"))
        rss=[]
        for _ in range(3):
            run=sp.run([d/"rss",exe,"--bench"],capture_output=True,check=True)
            rss.append(int(run.stderr))
        info["peak_rss_kib"][k]=rss
    values={k:{m:[] for m in ("snapshot_ms","wall_ms","p50_ns","p95_ns","p99_ns","mean_ns")} for k in order}
    for i in range(16):
        rng.shuffle(order)
        for k in order:
            snapshot,data=launch([app[k],"--snapshot"])
            if sha(data)!=SNAP: raise ValueError("snapshot drift")
            ms,output=launch([app[k],"--bench"])
            v=sorted(map(int,output.split()))
            if len(v)!=1200 or not v[0]>0: raise ValueError("bad samples")
            if i:
                for name,val in dict(snapshot_ms=snapshot,wall_ms=ms,p50_ns=st.median(v),
                                     p95_ns=v[1139],p99_ns=v[1187],mean_ns=st.mean(v)).items():
                    values[k][name].append(val)
    info["times"]={k:{name:stats(v) for name,v in vals.items()} for k,vals in values.items()}
    return info


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp),"--initial" in sys.argv),indent=2))
