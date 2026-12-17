"""Private scoring. Replay only reviewed, trusted source in a disposable environment."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess as sp
import tempfile
import time
import oracle
import raster
import screen

HERE=Path(__file__).resolve().parent
EXPECTED=json.loads((HERE/"oracle.json").read_text())
SIZE=480*270*4

def public(src,compiler,d):
    exe=d/"app"
    (d/"game.rill").write_text(src)
    start=time.perf_counter_ns()
    report=dict(compiled=False,public=False)
    try:
        p=sp.run([compiler/"rill","build","game.rill","--target","x86-64","--json","-o","app"],
                 cwd=d,capture_output=True,timeout=30)
        report["build_ms"]=(time.perf_counter_ns()-start)/1e6
        if p.returncode:
            report["feedback"]=p.stderr.decode(errors="replace").replace(str(d),"TRIAL").strip()[:600]
            return report
        report["compiled"]=True
        for flag in ("--snapshot","--test"):
            run=sp.run([exe,flag],cwd=d,stdin=sp.DEVNULL,capture_output=True,timeout=12,
                       env=dict(os.environ,SDL_VIDEODRIVER="dummy"))
            if run.returncode:
                raise ValueError(f"{flag} exit {run.returncode} "+run.stderr.decode(errors="replace").replace(str(d),"TRIAL")[:160])
            data=run.stdout
            if flag=="--test":
                if data: raise ValueError("unexpected --test output")
                continue
            if len(data)!=SIZE: raise ValueError(f"snapshot expected {SIZE} bytes, got {len(data)}")
            expected=raster.frame(161,134,0,0,3,0)
            if data!=expected:
                wrong=[i for i in range(0,SIZE,4) if data[i:i+4]!=expected[i:i+4]]
                def pixel(b,i): return int.from_bytes(b[i:i+4],"little")
                samples=" ".join(f"({i//4%480},{i//1920}) expected {pixel(expected,i)} got {pixel(data,i)}"
                                 for i in sorted({wrong[j*(len(wrong)-1)//3] for j in range(4)}))
                raise ValueError(f"snapshot pixel mismatches {len(wrong)}. "+samples)
        report.update(public=True,feedback="ok")
    except sp.TimeoutExpired:
        report["feedback"]="timeout"
    except ValueError as e:
        report["feedback"]=str(e)
    return report

def stream(cmd,d,frames,expected,arg=None):
    digest=hashlib.sha256()
    size=0
    with sp.Popen(["timeout","30",*cmd],cwd=d,stdin=sp.DEVNULL,
                  stdout=sp.DEVNULL if arg else sp.PIPE,stderr=sp.PIPE if arg else sp.DEVNULL) as p:
        for chunk in iter(lambda:(p.stderr if arg else p.stdout).read(1048576),b""):
            size+=len(chunk)
            digest.update(chunk)
        rc=p.wait()
    if rc or size!=frames*SIZE or digest.hexdigest()!=expected:
        raise ValueError(f"status {rc}, bytes {size}, digest {digest.hexdigest()}")
    return dict(frames=frames,sha256=expected)

# Instrument the callable renderer in a separate build to prove --bench renders
# what it times. Reuse its original declaration. The timed binaries are untouched.
TRACE=r"""
static int tracing;
void rill_scene(rl_buf f,rl_buf bg,int64_t t,int64_t y,uint64_t p,uint64_t b,uint64_t l,uint64_t m) {
    trial_render(f,bg,t,y,p,b,l,m);
    if (tracing && (f.n!=518400 || fwrite(f.p,1,f.n,stderr)!=f.n)) _Exit(88);
}
typedef void (*sky_fn)(rl_buf);
_Static_assert(_Generic(&rill_sky,sky_fn:1,default:0),"sky ABI");
static uint8_t sky_data[518400], before[518400], out[518400];
int main(int argc,char **argv) {
    if (argc>1) {tracing=1;return trial_main(argc,argv);}
    rl_buf s={sky_data,518400}, f={out,518400};
    rill_sky(s);
    memcpy(before,s.p,s.n);
    if (fwrite(s.p,1,s.n,stdout)!=s.n) return 80;
    int64_t t,y;
    uint64_t a,b,l,m;
    while (fread(&t,8,1,stdin)==1) {
        if (!fread(&y,8,1,stdin)||!fread(&a,8,1,stdin)||!fread(&b,8,1,stdin)||
            !fread(&l,8,1,stdin)||!fread(&m,8,1,stdin)) return 81;
        memset(out,127,sizeof out);
        rill_scene(f,s,t,y,a,b,l,m);
        if (memcmp(before,s.p,s.n) || fwrite(f.p,1,f.n,stdout)!=f.n) return 82;
    }
    return ferror(stdin);
}
"""

def trace(src,compiler,d):
    import struct
    c=sp.check_output([compiler/"rill","c","-"],input=src,text=True,cwd=d,timeout=15,stderr=sp.PIPE)
    c,n=re.subn(r"^void rill_scene(\([^\n]*\) \{)",r"void trial_render\1",c,flags=re.M)
    if n!=1: raise ValueError("scene definition")
    c=c.replace("int main(int argc,char **argv)", "int trial_main(int argc,char **argv)")
    exe=d/"trace"
    sp.run(["gcc","-O3","-std=c11","-ffp-contract=off","-x","c","-","-o",exe,"-lSDL3"],
           input=c+TRACE,cwd=d,text=True,check=True,capture_output=True,timeout=30)
    wire=b"".join(struct.pack("<qqQQQQ",*v) for v in EXPECTED["cases"])
    data=sp.check_output([exe],input=wire,cwd=d,timeout=12,stderr=sp.PIPE)
    if len(data)!=SIZE*(1+len(EXPECTED["cases"])) or oracle.sha(data[:SIZE])!=EXPECTED["sky"]:
        raise ValueError("sky ABI or length")
    if oracle.sha(data[SIZE:])!=EXPECTED["scenes"]: raise ValueError("scene mismatch")
    report=stream([exe,"--bench"],d,1200,EXPECTED["bench"],True)
    return dict(sky=EXPECTED["sky"],scenes=EXPECTED["scenes"],bench=report)

def flags(exe,d):
    data=sp.check_output([exe,"--bench"],cwd=d,stderr=sp.PIPE,timeout=15)
    if not re.fullmatch(rb"(?:[0-9]+\n){1200}",data) or min(map(int,data.split()))<=0:
        raise ValueError("expected 1200 positive timings")
    bad=sp.run([exe,"--unknown"],cwd=d,capture_output=True,timeout=5)
    if bad.returncode!=1 or not bad.stderr or bad.stdout: raise ValueError("unknown flag")
    return dict(timings=1200,bad_exit=bad.returncode)

def hidden(src,compiler,d):
    exe=d/"app"
    cases=[(s,r["sha256"]) for s,r in zip(oracle.scripts(),EXPECTED["runs"],strict=True)]
    checks=dict(flags=lambda:flags(exe,d),video=lambda:stream([exe,"--video"],d,360,EXPECTED["video"]),
                trace=lambda:trace(src,compiler,d),
                native=lambda:screen.plays(src,"x86-64",compiler,cases),
                arm=lambda:screen.plays(src,"aarch64",compiler,cases))
    out={}
    for k,fn in checks.items():
        try: out[k]=fn()
        except (ValueError,sp.SubprocessError) as err:
            out[k]=dict(error=str(err).replace(str(d),"TRIAL").replace(str(compiler),"PACKAGE")[:240])
    return out

def score(src,compiler):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        result=public(src,compiler,d)
        result.pop("build_ms",None)
        if result["compiled"]: result["checks"]=hidden(src,compiler,d)
        result["passed"]=result["public"] and all("error" not in v for v in result["checks"].values())
        return result

if __name__=="__main__":
    import sys
    compiler=Path(sys.argv[1]).resolve()
    src=(HERE.parents[1]/"apps/skylark.rill").read_text()
    report=score(src,compiler)
    print(json.dumps(report,indent=2))
    if not report["passed"]: raise SystemExit(1)
